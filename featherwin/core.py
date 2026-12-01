"""FeatherWin core: analysis, tweak catalog with per-tweak undo, deep cleaner, startup manager, RAM cleaner. Stdlib only."""
import csv, ctypes, glob, io, json, os, re, shutil, subprocess, sys, time, winreg

HKLM, HKCU = winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER
E = lambda k, d="": os.environ.get(k, d)
BACKUP = os.path.join(E("APPDATA", "."), "FeatherWin", "backup.json")
SVCROOT = "SYSTEM\\CurrentControlSet\\Services\\"
HIGH = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
k32 = ctypes.windll.kernel32 if os.name == "nt" else None
if k32: k32.GetTickCount64.restype = ctypes.c_ulonglong

def run(cmd, timeout=120):
    try: return subprocess.run(cmd, capture_output=True, text=True, creationflags=0x08000000, errors="ignore", timeout=timeout)
    except Exception: return subprocess.CompletedProcess(cmd, 1, "", "")

def is_admin():
    try: return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: return False

# ---------- registry helpers ----------
def rget(h, p, n):
    try:
        with winreg.OpenKey(h, p) as k: return winreg.QueryValueEx(k, n)[0]
    except OSError: return None
def rexists(h, p):
    try: winreg.CloseKey(winreg.OpenKey(h, p)); return True
    except OSError: return False
def rset(h, p, n, v):
    with winreg.CreateKeyEx(h, p, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, n, 0, winreg.REG_SZ if isinstance(v, str) else winreg.REG_DWORD, v)
def rdel(h, p, n):
    with winreg.OpenKey(h, p, 0, winreg.KEY_SET_VALUE) as k: winreg.DeleteValue(k, n)

# ---------- tweak catalog (risk: 1 safe, 2 balanced, 3 aggressive) ----------
def S(n, v): return (HKLM, SVCROOT + n, "Start", v)
POL, CDM = r"SOFTWARE\Policies\Microsoft\Windows", r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
MM = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
EDGE = r"SOFTWARE\Policies\Microsoft\Edge"
def T(i, cat, risk, en, es, regs=(), tasks=(), kind=None):
    return dict(id=i, cat=cat, risk=risk, name=(en, es), regs=list(regs), tasks=list(tasks), kind=kind)
TELE_TASKS = [r"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser",
  r"\Microsoft\Windows\Application Experience\ProgramDataUpdater", r"\Microsoft\Windows\Application Experience\StartupAppTask",
  r"\Microsoft\Windows\Customer Experience Improvement Program\Consolidator", r"\Microsoft\Windows\Customer Experience Improvement Program\UsbCeip",
  r"\Microsoft\Windows\Feedback\Siuf\DmClient", r"\Microsoft\Windows\Feedback\Siuf\DmClientOnScenarioDownload",
  r"\Microsoft\Windows\Windows Error Reporting\QueueReporting", r"\Microsoft\Windows\DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector"]
TW = [
 T("telemetry", "privacy", 1, "Disable telemetry & data collection (DiagTrack)", "Desactivar telemetría y recopilación de datos (DiagTrack)",
   [(HKLM, POL + r"\DataCollection", "AllowTelemetry", 0), (HKLM, POL + r"\DataCollection", "DoNotShowFeedbackNotifications", 1),
    S("DiagTrack", 4), S("dmwappushservice", 4)]),
 T("tele_tasks", "privacy", 1, "Disable telemetry scheduled tasks (CEIP, Appraiser...)", "Desactivar tareas programadas de telemetría (CEIP, Appraiser...)", tasks=TELE_TASKS),
 T("adid", "privacy", 1, "Disable advertising ID", "Desactivar ID de publicidad", [(HKCU, r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0)]),
 T("activity", "privacy", 1, "Disable activity history / Timeline", "Desactivar historial de actividad / Cronología",
   [(HKLM, POL + r"\System", n, 0) for n in ("PublishUserActivities", "UploadUserActivities", "EnableActivityFeed")]),
 T("tips", "privacy", 1, "Disable tips, suggestions & silent app installs", "Desactivar consejos, sugerencias e instalación silenciosa de apps",
   [(HKCU, CDM, n, 0) for n in ("SubscribedContent-338389Enabled", "SubscribedContent-338388Enabled", "SubscribedContent-310093Enabled",
    "SilentInstalledAppsEnabled", "SystemPaneSuggestionsEnabled", "SoftLandingEnabled", "OemPreInstalledAppsEnabled", "PreInstalledAppsEnabled")]),
 T("consumer", "privacy", 1, "Block promoted consumer apps", "Bloquear apps promocionadas", [(HKLM, POL + r"\CloudContent", "DisableWindowsConsumerFeatures", 1)]),
 T("bing", "privacy", 1, "Disable web results in Start search", "Desactivar resultados web en la búsqueda de Inicio",
   [(HKCU, r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled", 0), (HKCU, r"Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", 1)]),
 T("copilot", "privacy", 1, "Disable Windows Copilot", "Desactivar Windows Copilot", [(HKCU, r"Software\Policies\Microsoft\Windows\WindowsCopilot", "TurnOffWindowsCopilot", 1)]),
 T("wer", "privacy", 2, "Disable Windows Error Reporting", "Desactivar informe de errores de Windows",
   [(HKLM, r"SOFTWARE\Microsoft\Windows\Windows Error Reporting", "Disabled", 1), S("WerSvc", 4)]),
 T("edge", "perf", 1, "Stop Edge startup boost & background mode", "Detener el arranque anticipado y segundo plano de Edge",
   [(HKLM, EDGE, "StartupBoostEnabled", 0), (HKLM, EDGE, "BackgroundModeEnabled", 0)]),
 T("gamedvr", "perf", 1, "Disable Game DVR background recording", "Desactivar grabación en segundo plano Game DVR",
   [(HKCU, r"System\GameConfigStore", "GameDVR_Enabled", 0), (HKLM, POL + r"\GameDVR", "AllowGameDVR", 0)]),
 T("bgapps", "perf", 1, "Disable background apps", "Desactivar apps en segundo plano", [(HKCU, r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 1)]),
 T("delivery", "perf", 1, "Disable peer-to-peer update sharing", "Desactivar compartir actualizaciones entre equipos",
   [(HKLM, r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config", "DODownloadMode", 0)]),
 T("startdelay", "perf", 1, "Remove startup app delay", "Eliminar el retraso de apps de inicio", [(HKCU, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize", "StartupDelayInMSec", 0)]),
 T("shutdown", "perf", 2, "Faster shutdown (service timeout 2s)", "Apagado más rápido (timeout de servicios 2 s)", [(HKLM, r"SYSTEM\CurrentControlSet\Control", "WaitToKillServiceTimeout", "2000")]),
 T("mmcss", "perf", 2, "Prioritize foreground apps & games (MMCSS)", "Priorizar apps y juegos en primer plano (MMCSS)",
   [(HKLM, MM, "SystemResponsiveness", 0), (HKLM, MM, "NetworkThrottlingIndex", 0xFFFFFFFF),
    (HKLM, MM + r"\Tasks\Games", "GPU Priority", 8), (HKLM, MM + r"\Tasks\Games", "Priority", 6)]),
 T("throttle", "perf", 2, "Disable CPU power throttling", "Desactivar el limitador de energía de CPU", [(HKLM, r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "PowerThrottlingOff", 1)]),
 T("power", "perf", 2, "High performance power plan", "Plan de energía de alto rendimiento", kind="power"),
 T("atime", "perf", 2, "Stop NTFS last-access timestamps (less disk writes)", "Dejar de registrar último acceso NTFS (menos escrituras)", kind="atime"),
 T("sysmain", "perf", 3, "Disable SysMain/Superfetch (best on SSD)", "Desactivar SysMain/Superfetch (ideal con SSD)", [S("SysMain", 4)]),
 T("wsearch", "perf", 3, "Disable Windows Search indexing", "Desactivar indexado de Windows Search", [S("WSearch", 4)]),
 T("hiber", "perf", 3, "Disable hibernation & fast startup (frees GBs)", "Desactivar hibernación e inicio rápido (libera GBs)", kind="hiber"),
 T("xbox", "svc", 2, "Set Xbox services to manual", "Poner servicios de Xbox en manual", [S(n, 3) for n in ("XblAuthManager", "XblGameSave", "XboxNetApiSvc", "XboxGipSvc")]),
 T("svcmisc", "svc", 2, "Disable unused services (Fax, Remote Registry, Retail Demo...)", "Desactivar servicios sin uso (Fax, Registro remoto, Demo...)",
   [S("Fax", 4), S("RemoteRegistry", 4), S("RetailDemo", 4), S("MapsBroker", 3), S("WMPNetworkSvc", 3), S("PhoneSvc", 3), S("lfsvc", 3)]),
]
CATS = ["privacy", "perf", "svc"]

def _regs(t): return [r for r in t["regs"] if not r[1].startswith(SVCROOT) or rexists(r[0], r[1])]

def task_enabled(tn):
    r = run(["schtasks", "/query", "/tn", tn, "/xml"])
    return None if r.returncode else "<Enabled>false</Enabled>" not in r.stdout

def active_guid():
    m = re.search(r"([0-9a-fA-F-]{36})", run(["powercfg", "/getactivescheme"]).stdout); return m.group(1).lower() if m else None

def _kind_state(k):
    if k == "power": return active_guid() == HIGH
    if k == "hiber": return rget(HKLM, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled") == 0
    v = rget(HKLM, r"SYSTEM\CurrentControlSet\Control\FileSystem", "NtfsDisableLastAccessUpdate")
    return v is not None and (v & 1) == 1

def is_applied(t):
    if t["kind"]: return _kind_state(t["kind"])
    st = [rget(h, p, n) == v for h, p, n, v in _regs(t)]
    for tn in t["tasks"]:
        s = task_enabled(tn)
        if s is not None: st.append(not s)
    return all(st) if st else None

# ---------- backup ----------
def _load():
    try:
        with open(BACKUP, encoding="utf-8") as f: d = json.load(f)
    except Exception: d = {}
    if not isinstance(d, dict): d = {}
    if not isinstance(d.get("reg"), dict): d["reg"] = {}      # also migrates the old v1 backup format
    if not isinstance(d.get("tasks"), list): d["tasks"] = []
    return d
def _save(d):
    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    with open(BACKUP, "w", encoding="utf-8") as f: json.dump(d, f, indent=1)

def apply_tweak(t):
    b = _load(); k = t["kind"]; errs = []
    if k and not _kind_state(k):
        if k == "power": b["power"] = active_guid()
        else: b[k] = 1
        if k == "power": run(["powercfg", "/setactive", HIGH])
        elif k == "hiber": run(["powercfg", "/h", "off"])
        else: run(["fsutil", "behavior", "set", "disablelastaccess", "1"])
    for h, p, n, v in _regs(t):
        key = "%d|%s|%s" % (h, p, n)
        try:
            if key not in b["reg"]:
                old = rget(h, p, n); b["reg"][key] = old if isinstance(old, (int, str)) else None
            rset(h, p, n, v)
            if p.startswith(SVCROOT) and v == 4: run(["sc", "stop", p[len(SVCROOT):]])
        except OSError as e: errs.append("%s: %s" % (n, e))
    for tn in t["tasks"]:
        if task_enabled(tn):
            if tn not in b["tasks"]: b["tasks"].append(tn)
            run(["schtasks", "/change", "/tn", tn, "/disable"])
    _save(b)
    if errs: raise RuntimeError("\n".join(errs[:4]))

DEFAULT_SVC = {"DiagTrack": 2, "dmwappushservice": 3, "WerSvc": 3, "SysMain": 2, "WSearch": 2, "XblAuthManager": 3, "XblGameSave": 3,
               "XboxNetApiSvc": 3, "XboxGipSvc": 3, "Fax": 3, "RemoteRegistry": 4, "RetailDemo": 3, "MapsBroker": 2, "WMPNetworkSvc": 3, "PhoneSvc": 3, "lfsvc": 3}

def undo_tweak(t, force=True):
    """force=True (manual toggle): fall back to Windows defaults when there is no backup. force=False (undo all): only revert what we changed."""
    b = _load(); k = t["kind"]; errs = []
    if k:
        saved = b.pop(k, None)
        if (saved or force) and _kind_state(k):
            if k == "power": run(["powercfg", "/setactive", saved if isinstance(saved, str) else "381b4222-f694-41f0-9685-ff5bb260df2e"])
            elif k == "hiber": run(["powercfg", "/h", "on"])
            else: run(["fsutil", "behavior", "set", "disablelastaccess", "0"])
    for h, p, n, v in t["regs"]:
        key = "%d|%s|%s" % (h, p, n); svc = p[len(SVCROOT):] if p.startswith(SVCROOT) else None
        if key in b["reg"]: old = b["reg"].pop(key)
        elif force: old = DEFAULT_SVC.get(svc) if svc else None
        else: continue
        if svc and not rexists(h, p): continue
        try:
            if old is None: rdel(h, p, n)
            else: rset(h, p, n, old)
        except FileNotFoundError: pass
        except OSError as e: errs.append("%s: %s" % (n, e))
        if svc and old == 2: run(["sc", "start", svc])
    for tn in t["tasks"]:
        was = tn in b["tasks"]
        if was: b["tasks"].remove(tn)
        if (was or force) and task_enabled(tn) is False: run(["schtasks", "/change", "/tn", tn, "/enable"])
    _save(b)
    if errs: raise RuntimeError("\n".join(errs[:4]))

def undo_all():
    for t in TW:
        try: undo_tweak(t, False)
        except Exception: pass

def restore_point():
    return run(["powershell", "-NoProfile", "-Command", "Checkpoint-Computer -Description 'FeatherWin' -RestorePointType MODIFY_SETTINGS"], 90).returncode == 0

# ---------- analysis ----------
class _MEM(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in "abcdefg"]
class _FT(ctypes.Structure): _fields_ = [("lo", ctypes.c_ulong), ("hi", ctypes.c_ulong)]
def ram_percent():
    m = _MEM(); m.l = ctypes.sizeof(m); k32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.load
def _times():
    i, k, u = _FT(), _FT(), _FT(); k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    f = lambda x: (x.hi << 32) | x.lo; return f(i), f(k) + f(u)
def cpu_percent():
    a = _times(); time.sleep(0.4); b = _times(); tot = b[1] - a[1]
    return max(0, min(100, int(100 * (1 - (b[0] - a[0]) / tot)))) if tot else 0
def processes():
    rows = []
    for r in csv.reader(io.StringIO(run(["tasklist", "/fo", "csv", "/nh"]).stdout)):
        if len(r) >= 5: rows.append((r[0], int(re.sub(r"\D", "", r[4]) or 0)))
    return rows
def top_processes(n=12):
    agg = {}
    for name, kb in processes(): agg[name] = agg.get(name, 0) + kb
    return sorted(agg.items(), key=lambda x: -x[1])[:n]
def snapshot():
    return dict(ram=ram_percent(), cpu=cpu_percent(), free=shutil.disk_usage(E("SystemDrive", "C:") + "\\").free,
                up=k32.GetTickCount64() // 1000, start=sum(i["en"] for i in startup_items()), top=top_processes())
def score():
    rel = [t for t in TW if t["risk"] <= 2]; st = [is_applied(t) for t in rel]; st = [s for s in st if s is not None]
    return int(100 * sum(st) / len(st)) if st else 100

# ---------- cleaner ----------
def _targets():
    la, wd, pd = E("LOCALAPPDATA"), E("WINDIR", r"C:\Windows"), E("PROGRAMDATA")
    ch = lambda r: [r + "\\User Data\\*\\" + x for x in ("Cache", "Code Cache", "GPUCache")]
    return {"user_temp": [E("TEMP")], "win_temp": [wd + r"\Temp"], "wu": [wd + r"\SoftwareDistribution\Download"],
      "thumbs": [la + r"\Microsoft\Windows\Explorer\thumbcache_*.db"], "dumps": [la + r"\CrashDumps", wd + r"\Minidump", wd + r"\MEMORY.DMP"],
      "wer": [pd + r"\Microsoft\Windows\WER", la + r"\Microsoft\Windows\WER"], "logs": [wd + r"\Logs\CBS"],
      "do": [wd + r"\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache"],
      "shader": [la + r"\D3DSCache", la + r"\NVIDIA\DXCache", la + r"\AMD\DxCache"],
      "chrome": ch(la + r"\Google\Chrome"), "edge": ch(la + r"\Microsoft\Edge"), "brave": ch(la + r"\BraveSoftware\Brave-Browser"),
      "firefox": [la + r"\Mozilla\Firefox\Profiles\*\cache2"]}
CLEAN_IDS = list(_targets()) + ["recycle"]
SAFE_CLEAN = ["user_temp", "win_temp", "wu", "thumbs", "dumps", "wer", "logs", "do", "shader"]

def _kids(p):  # never touch this exe's own extraction folder (_MEIxxxx)
    me = getattr(sys, "_MEIPASS", "")
    return [e for e in os.scandir(p) if not e.name.startswith("_MEI") and e.path != me]
def _paths(cid): return [p for pat in _targets()[cid] if pat for p in glob.glob(pat)]
def _size(p):
    if os.path.isfile(p): return os.path.getsize(p)
    tot = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try: tot += os.lstat(os.path.join(r, f)).st_size
            except OSError: pass
    return tot
class _RB(ctypes.Structure): _fields_ = [("cb", ctypes.c_ulong), ("size", ctypes.c_longlong), ("n", ctypes.c_longlong)]
def clean_size(cid):
    if cid == "recycle":
        i = _RB(); i.cb = ctypes.sizeof(i); ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(i)); return i.size
    return sum(_size(p) if os.path.isfile(p) else sum(_size(e.path) for e in _kids(p)) for p in _paths(cid))
def clean(cid):
    before = clean_size(cid)
    if cid == "recycle": ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7); return before
    if cid == "wu": run(["net", "stop", "wuauserv", "/y"])
    for p in _paths(cid):
        if os.path.isfile(p):
            try: os.remove(p)
            except OSError: pass
        else:
            for e in _kids(p):
                try: shutil.rmtree(e.path) if e.is_dir(follow_symlinks=False) else os.remove(e.path)
                except OSError: pass
    if cid == "wu": run(["net", "start", "wuauserv"])
    return max(0, before - clean_size(cid))

# ---------- startup ----------
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPR = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\%s"
HEAVY = ("onedrive", "teams", "spotify", "discord", "steam", "adobe", "java", "skype", "epic", "dropbox", "zoom", "icloud", "itunes", "update", "cortana", "origin", "battle.net")
def _en(h, ap, n):
    v = rget(h, APPR % ap, n); return not (isinstance(v, bytes) and v and v[0] % 2 == 1)
def startup_items():
    out = []
    for h, p, ap in ((HKCU, RUN, "Run"), (HKLM, RUN, "Run"), (HKLM, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "Run32")):
        try:
            with winreg.OpenKey(h, p) as k:
                i = 0
                while True:
                    try: n, v, _ = winreg.EnumValue(k, i); i += 1
                    except OSError: break
                    out.append(dict(name=n, cmd=str(v), h=h, ap=ap, en=_en(h, ap, n)))
        except OSError: pass
    for d, h in ((E("APPDATA") + r"\Microsoft\Windows\Start Menu\Programs\Startup", HKCU), (E("PROGRAMDATA") + r"\Microsoft\Windows\Start Menu\Programs\StartUp", HKLM)):
        for f in (os.listdir(d) if os.path.isdir(d) else []):
            if f.lower() != "desktop.ini": out.append(dict(name=f, cmd=os.path.join(d, f), h=h, ap="StartupFolder", en=_en(h, "StartupFolder", f)))
    for i in out: i["heavy"] = any(x in (i["name"] + i["cmd"]).lower() for x in HEAVY)
    return out
def set_startup(i, enable):
    with winreg.CreateKeyEx(i["h"], APPR % i["ap"], 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, i["name"], 0, winreg.REG_BINARY, bytes([2 if enable else 3]) + bytes(11))

# ---------- RAM cleaner ----------
def ram_avail():
    m = _MEM(); m.l = ctypes.sizeof(m); k32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.b

def _priv(name):
    adv = ctypes.windll.advapi32; tok = ctypes.c_void_p()
    class LUID(ctypes.Structure): _fields_ = [("lo", ctypes.c_ulong), ("hi", ctypes.c_long)]
    class TP(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("luid", LUID), ("attr", ctypes.c_ulong)]
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    adv.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p)]
    adv.AdjustTokenPrivileges.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p]
    if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x28, ctypes.byref(tok)): return
    tp = TP(); tp.n = 1; tp.attr = 2
    adv.LookupPrivilegeValueW(None, name, ctypes.byref(tp.luid)); adv.AdjustTokenPrivileges(tok, 0, ctypes.byref(tp), 0, None, None)
    k32.CloseHandle(tok)

def free_ram():
    """Trims every process working set, then flushes the modified and standby page lists. Returns bytes of RAM made available."""
    before = ram_avail(); ps = ctypes.windll.psapi
    k32.OpenProcess.restype = ctypes.c_void_p; k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]; ps.EmptyWorkingSet.argtypes = [ctypes.c_void_p]
    arr = (ctypes.c_ulong * 4096)(); n = ctypes.c_ulong(); ps.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(n))
    for pid in arr[:n.value // 4]:
        if pid > 4:
            h = k32.OpenProcess(0x0500, 0, pid)
            if h: ps.EmptyWorkingSet(h); k32.CloseHandle(h)
    _priv("SeProfileSingleProcessPrivilege")
    for cmd in (3, 4):  # 3 = flush modified list, 4 = purge standby list
        c = ctypes.c_int(cmd); ctypes.windll.ntdll.NtSetSystemInformation(80, ctypes.byref(c), 4)
    time.sleep(0.5); return max(0, ram_avail() - before)
