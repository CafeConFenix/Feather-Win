"""FeatherWin health check: scans the whole PC and repairs what can be repaired automatically, ONLINE:
nothing here restarts the PC or schedules a repair at startup (no chkdsk /f at boot, no boot-time memory test).
Uses only tools built into Windows (PowerShell, DISM, SFC, Repair-Volume, winmgmt, pnputil, netsh, Windows Update API)."""
import base64, os, re, shutil, time, winreg
from . import core
from .core import HKLM, HKCU, E, run, rget, rset, rdel, rexists

DRIVE = E("SystemDrive", "C:")
WU_AU = r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
UAC = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"
WL = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
IFEO = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options"
SM = r"SYSTEM\CurrentControlSet\Control\Session Manager"
CBS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending"
WUR = r"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"
INET = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"

def ps(cmd, timeout=120):
    enc = base64.b64encode(cmd.encode("utf-16-le")).decode()   # EncodedCommand: no quoting problems
    return run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc], timeout).stdout.strip()

def I(id, cat, sev, en, es, detail="", fix=None, adv=None, reboot=False, order=5, defer=False):
    """sev: 3 critical, 2 warning, 1 suggestion. fix=None means manual (adv explains, go = buttons that open the right place).
    reboot=True only means 'finishes at your next normal restart'; defer=True means 'nothing to do now'."""
    return dict(id=id, cat=cat, sev=sev, title=(en, es), detail=detail, fix=fix, adv=adv, reboot=reboot, order=order, defer=defer, go=[])

def _go(en, es, target): return ((en, es), target)
DEVMGR = _go("Open Device Manager", "Abrir Administrador de dispositivos", "devmgmt.msc")
WUOPT = _go("Open optional driver updates", "Abrir actualizaciones opcionales de controladores", "ms-settings:windowsupdate-optionalupdates")
WU = _go("Open Windows Update", "Abrir Windows Update", "ms-settings:windowsupdate")
RECOVERY = _go("Open recovery options", "Abrir opciones de recuperación", "ms-settings:recovery")
BACKUP = _go("Open backup settings", "Abrir copia de seguridad", "ms-settings:backup")
NETWORK = _go("Open network settings", "Abrir configuración de red", "ms-settings:network-status")
MDSCHED = _go("Open Memory Diagnostic", "Abrir Diagnóstico de memoria", "mdsched.exe")
EVENTV = _go("Open Event Viewer", "Abrir Visor de eventos", "eventvwr.msc")
SECURITY = _go("Open Windows Security", "Abrir Seguridad de Windows", "windowsdefender:")
STORAGE = _go("Open storage settings", "Abrir almacenamiento", "ms-settings:storagesense")
STARTUP = _go("Open startup apps", "Abrir apps de inicio", "ms-settings:startupapps")
SERVICES = _go("Open Services", "Abrir Servicios", "services.msc")
TASKMGR = _go("Open Task Manager", "Abrir Administrador de tareas", "taskmgr.exe")
GO = {"disk_health": [BACKUP], "ssd_wear": [BACKUP], "disk_read": [BACKUP], "diskerr": [BACKUP], "bcd": [RECOVERY], "space": [STORAGE], "fs": [RECOVERY],
      "image": [RECOVERY, WU], "orphans": [STARTUP], "heavy": [STARTUP], "svc": [SERVICES], "wu_off": [WU], "wupdate": [WU], "defender": [SECURITY],
      "firewall": [SECURITY], "drivers": [DEVMGR, WUOPT], "crashes": [WUOPT, EVENTV], "ram": [TASKMGR], "ram_bad": [MDSCHED], "ram_test": [MDSCHED],
      "whea": [EVENTV], "net_off": [NETWORK], "net_dns": [NETWORK], "net_proxy": [NETWORK]}
TRIED = set()   # issues FeatherWin already tried to fix automatically in this session
_state = {}

_av = None
def third_party_av():
    global _av
    if _av is None:
        names = ps("(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntivirusProduct -ErrorAction SilentlyContinue).displayName").splitlines()
        _av = [n for n in names if n.strip() and "defender" not in n.lower()]
    return _av

def _exe(cmd):
    m = re.match(r'\s*"([^"]+)"', cmd) or re.match(r"\s*(\S+?\.(?:exe|bat|cmd|com|lnk))", cmd, re.I)
    return os.path.expandvars(m.group(1)) if m else None
def _exists(p): return os.path.exists(p) or bool(shutil.which(p))

# ---------- fixes (all online, no restart) ----------
def fix_clean():
    for c in core.SAFE_CLEAN + ["recycle"]: core.clean(c)

def fix_tweaks():
    errs = []
    for t in core.TW:
        if t["risk"] <= 2 and core.is_applied(t) is False:
            try: core.apply_tweak(t)
            except Exception as e: errs.append(str(e))
    if errs: raise RuntimeError("; ".join(errs[:3]))

def fix_image():
    run(["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"], 5400); run(["sfc", "/scannow"], 5400)

WU_DRV = """$ErrorActionPreference = 'SilentlyContinue'
$s = New-Object -ComObject Microsoft.Update.Session
$r = $s.CreateUpdateSearcher().Search("IsInstalled=0 and Type='Driver' and IsHidden=0")
if ($r.Updates.Count -gt 0) {
  $c = New-Object -ComObject Microsoft.Update.UpdateColl
  foreach ($u in $r.Updates) { $u.AcceptEula() | Out-Null; [void]$c.Add($u) }
  $d = $s.CreateUpdateDownloader(); $d.Updates = $c; [void]$d.Download()
  $i = $s.CreateUpdateInstaller(); $i.Updates = $c; [void]$i.Install()
}"""
def fix_drivers():
    for sv in ("wuauserv", "bits"): run(["sc", "start", sv])
    ps(WU_DRV, 3600); run(["pnputil", "/scan-devices"], 120)

def _online(): return ps("Test-Connection -ComputerName 1.1.1.1 -Count 2 -Quiet", 40) == "True"

def fix_dns():
    up = "Get-NetAdapter | Where-Object Status -eq 'Up' | ForEach-Object { %s }"
    ps(up % "Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses"); run(["ipconfig", "/flushdns"])
    if not ps("(Resolve-DnsName example.com -Type A -ErrorAction SilentlyContinue | Select-Object -First 1).IPAddress"):
        ps(up % "Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses ('1.1.1.1','8.8.8.8')"); run(["ipconfig", "/flushdns"])

def fix_net():
    ps("Get-NetAdapter | Where-Object { $_.Status -eq 'Disabled' -and $_.HardwareInterface } | Enable-NetAdapter -Confirm:$false")
    run(["ipconfig", "/release"], 60); run(["ipconfig", "/renew"], 90); run(["ipconfig", "/flushdns"])
    if not _online(): run(["netsh", "winsock", "reset"]); run(["netsh", "int", "ip", "reset"])   # these finish at the next normal restart

def fix_proxy(): rset(HKCU, INET, "ProxyEnable", 0)

def fix_wmi(): run(["winmgmt", "/salvagerepository"], 300); run(["net", "start", "winmgmt"], 60)

def fix_wu():
    for sv in ("wuauserv", "bits", "cryptsvc", "msiserver"): run(["net", "stop", sv, "/y"], 60)
    wd = E("WINDIR", r"C:\Windows"); stamp = time.strftime("%Y%m%d%H%M%S"); old = []
    for d in (r"\SoftwareDistribution", r"\System32\catroot2"):
        try: os.rename(wd + d, wd + d + ".old" + stamp); old.append(wd + d + ".old" + stamp)
        except OSError: pass
    for sv in ("cryptsvc", "bits", "wuauserv", "msiserver"): run(["net", "start", sv], 60)
    for p in old: shutil.rmtree(p, ignore_errors=True)

def _spotfix(vols):
    def fix():
        for v in vols: ps("Repair-Volume -DriveLetter %s -SpotFix" % v, 1800)   # seconds of downtime, never a full chkdsk /f at boot
    return fix

# ---------- deep repair: Windows' own check-and-repair tools, online, no restart ----------
def _defender():
    if not third_party_av(): ps("Update-MpSignature -ErrorAction SilentlyContinue; Start-MpScan -ScanType QuickScan -ErrorAction SilentlyContinue", 3600)
def _trim(): ps("Get-Volume | Where-Object { $_.DriveType -eq 'Fixed' -and $_.DriveLetter } | ForEach-Object { Optimize-Volume -DriveLetter $_.DriveLetter -ReTrim -ErrorAction SilentlyContinue }", 600)
DEEP = [
 (("Repairing the Windows image (DISM /RestoreHealth)", "Reparando la imagen de Windows (DISM /RestoreHealth)"), lambda: run(["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"], 5400)),
 (("Checking and repairing system files (SFC /scannow)", "Comprobando y reparando archivos del sistema (SFC /scannow)"), lambda: run(["sfc", "/scannow"], 5400)),
 (("Cleaning the Windows component store (DISM)", "Limpiando el almacén de componentes de Windows (DISM)"), lambda: run(["dism", "/Online", "/Cleanup-Image", "/StartComponentCleanup"], 3600)),
 (("Updating Defender and running a quick scan", "Actualizando Defender y analizando (rápido)"), _defender),
 (("Optimizing SSDs (TRIM)", "Optimizando SSD (TRIM)"), _trim),
]

# ---------- checks ----------
def _n(x):
    try: return float(x)
    except Exception: return 0.0

def c_disk():
    bad, wear, hot, rd = [], [], [], []
    for l in ps("Get-PhysicalDisk | ForEach-Object { $r = $_ | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue; $_.FriendlyName + '|' + $_.HealthStatus + '|' + $_.OperationalStatus + '|' + $r.Wear + '|' + $r.Temperature + '|' + $r.ReadErrorsUncorrected }").splitlines():
        if "|" not in l: continue
        name, hs, op, w, tmp, e = (l.strip().split("|") + [""] * 6)[:6]
        if hs.strip() not in ("Healthy", "") or op.strip() not in ("OK", ""): bad.append("%s: %s/%s" % (name, hs, op))
        if _n(w) >= 80: wear.append("%s (%d%%)" % (name, _n(w)))
        if _n(tmp) >= 70: hot.append("%s (%d °C)" % (name, _n(tmp)))
        if _n(e) > 0: rd.append(name)
    out = []
    if bad: out.append(I("disk_health", "disk", 3, "A drive reports health problems", "Un disco informa de problemas de salud", "; ".join(bad),
        adv=("Back up your files NOW and plan to replace this drive. Software cannot repair failing hardware.", "Haz copia de tus archivos YA y planea cambiar este disco. Ningún programa puede reparar un disco que se está estropeando.")))
    if rd: out.append(I("disk_read", "disk", 3, "A drive has unrecoverable read errors", "Un disco tiene errores de lectura irrecuperables", ", ".join(rd),
        adv=("Back up your files NOW; the drive is failing.", "Haz copia de tus archivos YA; el disco se está estropeando.")))
    if wear: out.append(I("ssd_wear", "disk", 2, "An SSD is close to the end of its life", "Un SSD está cerca del final de su vida útil", ", ".join(wear),
        adv=("Keep a backup and plan to replace it soon.", "Mantén una copia de seguridad y planea cambiarlo pronto.")))
    if hot: out.append(I("disk_hot", "disk", 2, "A drive is running too hot", "Un disco está demasiado caliente", ", ".join(hot),
        adv=("Clean dust and improve airflow around the drive.", "Limpia el polvo y mejora la ventilación del disco.")))
    return out

def c_space():
    d = shutil.disk_usage(DRIVE + "\\"); pct = 100 * d.free / d.total
    if pct >= 10: return []
    return [I("space", "disk", 3 if pct < 5 else 2, "The system drive is almost full", "El disco del sistema está casi lleno",
              "%.0f%% free (%.1f GB)" % (pct, d.free / 2**30), fix_clean)]

def c_junk():
    n = sum(core.clean_size(c) for c in core.SAFE_CLEAN + ["recycle"])
    return [I("junk", "disk", 1, "Junk files can be removed", "Hay archivos basura que se pueden eliminar", "%.1f GB" % (n / 2**30), fix_clean)] if n > 300 * 2**20 else []

def c_dirty():
    vols = [l.strip() for l in ps("Get-Volume | Where-Object { $_.DriveType -eq 'Fixed' -and $_.DriveLetter -and $_.FileSystem -eq 'NTFS' } | ForEach-Object { $_.DriveLetter }").splitlines() if l.strip()] or [DRIVE[0]]
    bad = [v for v in vols if re.search(r"(?<!No)ErrorsFound", ps("Repair-Volume -DriveLetter %s -Scan" % v, 900))]   # online scan, same as chkdsk /scan
    return [I("fs", "disk", 3, "The file system has errors", "El sistema de archivos tiene errores", ", ".join(v + ":" for v in bad), _spotfix(bad), reboot=True, order=8)] if bad else []

def c_image():
    out = ps("(Repair-WindowsImage -Online -CheckHealth).ImageHealthState", 300)
    if out and out != "Healthy":
        return [I("image", "system", 3, "Windows system files are damaged", "Archivos del sistema de Windows dañados", out, fix_image, order=9)]
    return []

def c_boot():
    if run(["bcdedit", "/enum", "{current}"]).returncode:
        return [I("bcd", "boot", 3, "The boot configuration (BCD) cannot be read", "No se puede leer la configuración de arranque (BCD)",
                  adv=("Boot USB > Repair your computer > Startup Repair. FeatherWin does not rewrite the bootloader because a mistake could stop Windows from starting.",
                       "USB de arranque > Reparar el equipo > Reparación de inicio. FeatherWin no reescribe el cargador de arranque porque un error podría impedir que Windows inicie."))]
    return []

def c_reboot():
    out = []
    if any(rexists(HKLM, p) for p in (CBS, WUR)) or rget(HKLM, SM, "PendingFileRenameOperations"):
        out.append(I("reboot", "system", 1, "Windows has changes waiting for your next restart", "Windows tiene cambios pendientes para tu próximo reinicio", defer=True,
                     adv=("Nothing to do now: restart normally whenever you like.", "Nada que hacer ahora: reinicia con normalidad cuando quieras.")))
    days = core.k32.GetTickCount64() // 86400000
    if days >= 14:
        out.append(I("uptime", "system", 1, "The PC has not been restarted in a long time", "El PC lleva mucho tiempo sin reiniciarse", "%d days" % days, defer=True,
                     adv=("A normal restart when convenient frees memory and applies updates.", "Un reinicio normal cuando te venga bien libera memoria y aplica actualizaciones.")))
    return out

def c_startup():
    items = [i for i in core.startup_items() if i["en"]]; out = []
    orphans = [i for i in items if (p := _exe(i["cmd"])) and not _exists(p)]
    heavy = [i for i in items if i["heavy"] and i not in orphans]
    if orphans:
        out.append(I("orphans", "boot", 2, "Startup entries point to files that no longer exist", "Entradas de inicio que apuntan a archivos que ya no existen",
                     ", ".join(i["name"] for i in orphans), lambda: [core.set_startup(i, False) for i in orphans]))
    if heavy:
        out.append(I("heavy", "boot", 1, "Programs that slow down Windows startup", "Programas que ralentizan el inicio de Windows",
                     ", ".join(i["name"] for i in heavy), lambda: [core.set_startup(i, False) for i in heavy]))
    return out

ESS = {"Winmgmt": 2, "EventLog": 2, "Schedule": 2, "CryptSvc": 2, "Dhcp": 2, "Dnscache": 2, "Audiosrv": 2, "Themes": 2, "wuauserv": 3, "BITS": 3}
def c_services():
    bad = [n for n in ESS if rget(HKLM, core.SVCROOT + n, "Start") == 4]
    def fix():
        for n in bad:
            rset(HKLM, core.SVCROOT + n, "Start", ESS[n])
            if ESS[n] == 2: run(["sc", "start", n])
    return [I("svc", "system", 2, "Essential Windows services are disabled", "Servicios esenciales de Windows desactivados", ", ".join(bad), fix)] if bad else []

def c_wmi():
    out = ps("try { (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).Caption } catch { 'WMIERR' }", 60)
    return [I("wmi", "system", 2, "The WMI repository is damaged", "El repositorio WMI está dañado", "", fix_wmi, order=3)] if "WMIERR" in out else []

def c_wupdate():
    if _state.get("net") is False: return []
    out = ps("try { $null = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().Search(\"IsInstalled=0 and Type='Software' and IsHidden=0\"); 'OK' } catch { 'WUERR' }", 180)
    return [I("wupdate", "system", 2, "Windows Update is broken", "Windows Update está roto", "", fix_wu, order=3)] if "WUERR" in out else []

def c_policies():
    out = []
    if rget(HKLM, WU_AU, "NoAutoUpdate") == 1:
        out.append(I("wu_off", "security", 2, "Automatic Windows updates are blocked", "Las actualizaciones automáticas de Windows están bloqueadas", "", lambda: rdel(HKLM, WU_AU, "NoAutoUpdate")))
    if rget(HKLM, UAC, "EnableLUA") == 0:
        out.append(I("uac", "security", 3, "User Account Control (UAC) is turned off", "El Control de cuentas de usuario (UAC) está desactivado", "", lambda: rset(HKLM, UAC, "EnableLUA", 1), reboot=True))
    return out

def c_security():
    if third_party_av(): return []
    out = []; pol = rget(HKLM, r"SOFTWARE\Policies\Microsoft\Windows Defender", "DisableAntiSpyware") == 1
    if ps("(Get-MpComputerStatus -ErrorAction SilentlyContinue).RealTimeProtectionEnabled") == "False" or pol:
        def fix():
            if pol: rdel(HKLM, r"SOFTWARE\Policies\Microsoft\Windows Defender", "DisableAntiSpyware")
            ps("Set-MpPreference -DisableRealtimeMonitoring $false")
        out.append(I("defender", "security", 3, "No antivirus is protecting this PC", "Ningún antivirus protege este PC", "Windows Defender real-time protection is off", fix))
    fw = ps("(Get-NetFirewallProfile | Where-Object { -not $_.Enabled }).Name -join ', '")
    if fw: out.append(I("firewall", "security", 3, "Windows Firewall is turned off", "El Firewall de Windows está desactivado", fw,
                        lambda: run(["netsh", "advfirewall", "set", "allprofiles", "state", "on"])))
    return out

SEC_EXES = ("msmpeng.exe", "mbam.exe", "chrome.exe", "msedge.exe", "firefox.exe", "explorer.exe", "cmd.exe", "powershell.exe", "regedit.exe", "msconfig.exe")
def c_hijack():
    out = []; sh, ui = rget(HKLM, WL, "Shell"), rget(HKLM, WL, "Userinit")
    if isinstance(sh, str) and sh.strip().lower() != "explorer.exe":
        out.append(I("shell", "registry", 3, "The Windows shell setting was altered (possible malware)", "El shell de Windows fue alterado (posible malware)", sh, lambda: rset(HKLM, WL, "Shell", "explorer.exe")))
    exp = (E("SYSTEMROOT", r"C:\Windows") + r"\system32\userinit.exe,")
    if isinstance(ui, str) and ui.replace(" ", "").lower() != exp.lower():
        out.append(I("userinit", "registry", 3, "The Windows logon setting was altered (possible malware)", "El inicio de sesión de Windows fue alterado (posible malware)", ui, lambda: rset(HKLM, WL, "Userinit", exp)))
    bad = []
    try:
        with winreg.OpenKey(HKLM, IFEO) as k:
            i = 0
            while True:
                try: n = winreg.EnumKey(k, i); i += 1
                except OSError: break
                d = rget(HKLM, IFEO + "\\" + n, "Debugger")
                if d and (n.lower() in SEC_EXES or ((p := _exe(str(d))) and not _exists(p))): bad.append(n)
    except OSError: pass
    if bad:
        out.append(I("ifeo", "registry", 3, "Programs are being hijacked through the registry", "Hay programas secuestrados a través del registro", ", ".join(bad),
                     lambda: [rdel(HKLM, IFEO + "\\" + n, "Debugger") for n in bad]))
    return out

def c_drivers():
    out = ps("Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Error' -and $_.Problem -ne 'CM_PROB_DISABLED' } | ForEach-Object { $_.FriendlyName + ' [' + $_.Class + ']' }")
    names = [l.strip() for l in out.splitlines() if l.strip()]
    return [I("drivers", "drivers", 2, "Devices with missing or faulty drivers", "Dispositivos con controladores que faltan o fallan", ", ".join(names)[:220], fix_drivers, order=6,
              adv=("Device Manager > right-click the device > Update driver. For chipset/PCI devices, download the driver from your PC or motherboard manufacturer.",
                   "Administrador de dispositivos > clic derecho en el dispositivo > Actualizar controlador. Para chipset/PCI, descarga el controlador de la web del fabricante del PC o de la placa."))] if names else []

_ev = {}
def _events(flt):
    if flt not in _ev:
        o = ps("(Get-WinEvent -FilterHashtable @{LogName='System';%s;StartTime=(Get-Date).AddDays(-30)} -ErrorAction SilentlyContinue | Measure-Object).Count" % flt, 180)
        _ev[flt] = int(o) if o.isdigit() else 0
    return _ev[flt]

def c_events():
    out = []; d = _events("ProviderName='disk';Id=7,11,51,153"); c = _events("Id=41,1001")
    if d: out.append(I("diskerr", "disk", 3, "Disk errors were logged in the last 30 days", "Se registraron errores de disco en los últimos 30 días", "%d" % d,
                       adv=("Back up your data and check the drive and its cable.", "Haz copia de tus datos y revisa el disco y su cable.")))
    if c: out.append(I("crashes", "system", 2 if c >= 3 else 1, "Unexpected shutdowns or blue screens", "Apagados inesperados o pantallazos azules", "%d (30 days)" % c,
                       adv=("Install driver updates, check temperatures and RAM. Repeated crashes often mean failing hardware or overheating.",
                            "Instala actualizaciones de controladores y revisa temperaturas y RAM. Los fallos repetidos suelen indicar hardware dañado o sobrecalentamiento.")))
    return out

def c_memhw():
    out = []; last = ps("(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-MemoryDiagnostics-Results'} -MaxEvents 1 -ErrorAction SilentlyContinue).Id")
    whea = _events("ProviderName='Microsoft-Windows-WHEA-Logger'"); crashes = _events("Id=41,1001")
    if last == "1201":
        out.append(I("ram_bad", "hardware", 3, "The memory test found faulty RAM", "El test de memoria encontró RAM defectuosa", "",
                     adv=("Reseat the RAM modules; if it fails again, replace the faulty module (test them one at a time).", "Recoloca los módulos de RAM; si vuelve a fallar, cambia el módulo defectuoso (pruébalos de uno en uno).")))
    elif whea or crashes >= 3:
        out.append(I("ram_test", "hardware", 2, "RAM should be tested (crashes or hardware errors found)", "Conviene probar la RAM (hay fallos o errores de hardware)", "",
                     adv=("Do it when convenient: the Windows memory test needs a restart and takes about 15-30 minutes. FeatherWin never schedules it for you.",
                          "Hazlo cuando te venga bien: el test de memoria de Windows necesita reiniciar y tarda unos 15-30 minutos. FeatherWin nunca lo programa por ti.")))
    if whea:
        out.append(I("whea", "hardware", 2, "Windows reported hardware errors (CPU, RAM or PCIe)", "Windows registró errores de hardware (CPU, RAM o PCIe)", "%d (30 days)" % whea,
                     adv=("Update BIOS and chipset drivers, check temperatures and that components are seated. See Event Viewer > System > WHEA-Logger.",
                          "Actualiza la BIOS y los controladores del chipset, revisa temperaturas y que los componentes estén bien conectados. Visor de eventos > Sistema > WHEA-Logger.")))
    return out

def c_network():
    ping = ps("Test-Connection -ComputerName 1.1.1.1 -Count 2 -Quiet", 40) == "True"
    dns = bool(ps("(Resolve-DnsName example.com -Type A -ErrorAction SilentlyContinue | Select-Object -First 1).IPAddress", 40))
    _state["net"] = bool(ping or dns)
    if not ping and not dns:
        return [I("net_off", "network", 2, "No internet connection", "Sin conexión a internet", "", fix_net, order=2,
                  adv=("Check the router, cable or Wi-Fi. FeatherWin already reset the network settings.", "Revisa el router, el cable o el Wi-Fi. FeatherWin ya restableció la red."))]
    if ping and not dns:
        return [I("net_dns", "network", 2, "DNS is failing (websites do not load)", "El DNS falla (las webs no cargan)", "", fix_dns, order=2,
                  adv=("Set DNS to automatic or 1.1.1.1 in your network adapter.", "Pon el DNS en automático o 1.1.1.1 en tu adaptador de red."))]
    if rget(HKCU, INET, "ProxyEnable") == 1:
        http = ps("try { (Invoke-WebRequest 'http://www.msftconnecttest.com/connecttest.txt' -UseBasicParsing -TimeoutSec 10).Content } catch { '' }", 40)
        if "Microsoft" not in http:
            return [I("net_proxy", "network", 2, "A broken proxy is blocking the internet", "Un proxy roto está bloqueando internet", "", fix_proxy, order=2,
                      adv=("Turn off the proxy in Settings > Network > Proxy.", "Desactiva el proxy en Configuración > Red > Proxy."))]
    return []

def c_pagefile():
    if ps("(Get-CimInstance Win32_ComputerSystem).AutomaticManagedPagefile") == "False" and ps("(Get-CimInstance Win32_PageFileSetting | Measure-Object).Count") == "0":
        return [I("pagefile", "system", 2, "Virtual memory (page file) is disabled", "La memoria virtual (archivo de paginación) está desactivada", "",
                  lambda: ps("Set-CimInstance -Query 'SELECT * FROM Win32_ComputerSystem' -Property @{AutomaticManagedPagefile=$true}"), reboot=True)]
    return []

def c_ram():
    p = core.ram_percent()
    return [I("ram", "system", 1, "Memory is under pressure", "La memoria está muy usada", "%d%%" % p, lambda: core.free_ram(), order=7)] if p > 85 else []

def c_tweaks():
    todo = [t for t in core.TW if t["risk"] <= 2 and core.is_applied(t) is False]
    return [I("tweaks", "optimize", 1, "%d Windows optimizations are not applied" % len(todo), "%d optimizaciones de Windows sin aplicar" % len(todo),
              "telemetry, background apps, power, services...", fix_tweaks, order=4)] if todo else []

CHECKS = [
 (c_network, ("Network and internet", "Red e internet")), (c_disk, ("Drive health (SMART, wear, temperature)", "Salud de discos (SMART, desgaste, temperatura)")),
 (c_space, ("Free disk space", "Espacio libre en disco")), (c_junk, ("Junk files", "Archivos basura")),
 (c_dirty, ("File system errors (online scan)", "Errores del sistema de archivos (análisis en línea)")), (c_image, ("Windows system files (DISM)", "Archivos del sistema de Windows (DISM)")),
 (c_boot, ("Boot configuration", "Configuración de arranque")), (c_reboot, ("Pending restarts and uptime", "Reinicios pendientes")),
 (c_startup, ("Startup programs", "Programas de inicio")), (c_services, ("Essential services", "Servicios esenciales")),
 (c_wmi, ("WMI repository", "Repositorio WMI")), (c_wupdate, ("Windows Update health", "Estado de Windows Update")),
 (c_policies, ("Updates and UAC", "Actualizaciones y UAC")), (c_security, ("Antivirus and firewall", "Antivirus y firewall")),
 (c_hijack, ("Registry integrity", "Integridad del registro")), (c_drivers, ("Drivers and devices", "Controladores y dispositivos")),
 (c_events, ("Crash and error history", "Historial de fallos")), (c_memhw, ("RAM and hardware errors", "RAM y errores de hardware")),
 (c_pagefile, ("Virtual memory", "Memoria virtual")), (c_ram, ("Memory usage", "Uso de memoria")), (c_tweaks, ("Windows optimizations", "Optimizaciones de Windows")),
]

def scan(progress=None, keep_tried=False):
    global _av
    _av = None; _ev.clear(); _state.clear(); out = []
    if not keep_tried: TRIED.clear()
    for n, (fn, name) in enumerate(CHECKS):
        if progress: progress(n, len(CHECKS), name)
        try: out += fn()
        except Exception: pass  # one failing check never stops the scan
    for i in out:
        i["go"] = GO.get(i["id"], [])
        if i["id"] in TRIED and i["fix"] and not i["defer"]:   # tried automatically and it persists: hand over to the user with shortcuts
            i["fix"] = None
            i["adv"] = i["adv"] or ("FeatherWin already tried to repair this automatically and Windows did not accept it. Use the button to finish it by hand.",
                                    "FeatherWin ya intentó repararlo automáticamente y Windows no lo aceptó. Usa el botón para terminarlo a mano.")
    return sorted(out, key=lambda i: -i["sev"])

def fix_all(issues, progress=None, deep=False):
    """Restore point, then every automatic fix (network first), then optional deep repair. Never restarts the PC. Returns [(issue, ok, error)]."""
    ps("Enable-ComputerRestore -Drive '%s\\'" % DRIVE); core.restore_point()
    res, seen = [], set()
    todo = sorted([i for i in issues if i["fix"]], key=lambda i: i["order"])
    skip = [i for i in todo if deep and i["fix"] is fix_image]       # the deep repair already includes DISM + SFC
    todo = [i for i in todo if i not in skip]; total = len(todo) + (len(DEEP) if deep else 0)
    for n, i in enumerate(todo):
        if progress: progress(n, total, i)
        TRIED.add(i["id"])
        if i["fix"] in seen: res.append((i, True, "")); continue
        seen.add(i["fix"])
        try: i["fix"](); res.append((i, True, ""))
        except Exception as e: res.append((i, False, str(e)))
    if deep:
        for k, (name, fn) in enumerate(DEEP):
            if progress: progress(len(todo) + k, total, {"title": name})
            try: fn()
            except Exception: pass
    for i in skip: TRIED.add(i["id"]); res.append((i, True, ""))
    run(["ipconfig", "/flushdns"])
    try: core.free_ram()
    except Exception: pass
    return res
