import ctypes
LANGS = ("en", "es")
cur = "en"
def detect():
    global cur
    try: cur = "es" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xFF == 0x0A else "en"
    except Exception: cur = "en"
def set_lang(l):
    global cur; cur = l
def t(k):
    v = L.get(k)
    return v[LANGS.index(cur)] if v else k
def pick(tup): return tup[LANGS.index(cur)]
L = {
"health": ("Health check", "Revisión del PC"), "dash": ("Dashboard", "Panel"), "opt": ("Optimize", "Optimizar"),
"clean": ("Cleaner", "Limpiador"), "start": ("Startup", "Inicio"),
"sub": ("Safe optimizer for Windows 10 / 11", "Optimizador seguro para Windows 10 / 11"),
"hsub": ("Scans your disks, registry, boot files, services, security, drivers and startup for anything that can slow down or break Windows, then repairs it for you.",
         "Revisa discos, registro, archivos de arranque, servicios, seguridad, controladores e inicio buscando todo lo que pueda ralentizar o romper Windows, y lo repara por ti."),
"analyzepc": ("🔍  Analyze PC", "🔍  Analizar PC"), "fixall": ("🛠  Fix & optimize everything", "🛠  Arreglar y optimizar todo"),
"again": ("Analyze again", "Analizar de nuevo"),
"hintro": ("Press 'Analyze PC'. It takes a few minutes and changes nothing until you press 'Fix & optimize'. Checked: drive health, free space, file system, Windows system files, boot configuration, startup programs, services, updates, antivirus, firewall, registry integrity, drivers, crash history, virtual memory and optimizations.",
           "Pulsa 'Analizar PC'. Tarda unos minutos y no cambia nada hasta que pulses 'Arreglar y optimizar'. Se revisa: salud del disco, espacio libre, sistema de archivos, archivos de Windows, configuración de arranque, programas de inicio, servicios, actualizaciones, antivirus, firewall, integridad del registro, controladores, historial de fallos, memoria virtual y optimizaciones."),
"hsum": ("{c} critical · {w} warnings · {i} suggestions", "{c} críticos · {w} avisos · {i} sugerencias"),
"allok": ("✓ Your PC is in great shape. Nothing to fix.", "✓ Tu PC está en perfecto estado. Nada que arreglar."),
"auto": ("AUTO-FIX", "AUTOMÁTICO"), "manual": ("MANUAL", "MANUAL"), "fixing": ("Fixing", "Arreglando"),
"rescan": ("Re-checking everything", "Comprobando todo de nuevo"),
"fixconfirm": ("FeatherWin will create a restore point, then fix everything marked AUTO-FIX and apply the safe optimizations. System file repair can take 15+ minutes: keep the PC on and plugged in. Continue?",
               "FeatherWin creará un punto de restauración, arreglará todo lo marcado como AUTOMÁTICO y aplicará las optimizaciones seguras. La reparación de archivos del sistema puede tardar más de 15 minutos: deja el PC encendido y enchufado. ¿Continuar?"),
"fixdone": ("Finished: {ok} fixed, {bad} failed, {m} item(s) need your attention (see the list).", "Terminado: {ok} arreglados, {bad} con error, {m} elemento(s) requieren tu atención (mira la lista)."),
"restartq": ("Some repairs need a restart to finish. Restart now?", "Algunas reparaciones necesitan reiniciar para terminar. ¿Reiniciar ahora?"),
"go": ("⚡  Optimize now", "⚡  Optimizar ahora"), "lvl": ("Optimization level", "Nivel de optimización"),
"p1": ("Safe", "Seguro"), "p2": ("Balanced", "Equilibrado"), "p3": ("Aggressive", "Agresivo"),
"d1": ("Privacy & telemetry, ads and tips, Game DVR, background apps, update sharing, Edge background mode. No side effects.",
       "Privacidad y telemetría, anuncios y consejos, Game DVR, apps en segundo plano, compartir actualizaciones, Edge en segundo plano. Sin efectos secundarios."),
"d2": ("Safe + faster shutdown, game/app priority, no CPU throttling, High performance plan, fewer disk writes, Xbox/unused services off. Laptops use more battery.",
       "Seguro + apagado rápido, prioridad a juegos/apps, sin limitador de CPU, plan Alto rendimiento, menos escrituras en disco, servicios Xbox/sin uso desactivados. Los portátiles gastan más batería."),
"d3": ("Balanced + turns off SysMain, search indexing and hibernation/fast startup. Best on SSD desktops; searches get slower.",
       "Equilibrado + desactiva SysMain, indexado de búsqueda e hibernación/inicio rápido. Ideal en sobremesa con SSD; las búsquedas serán más lentas."),
"alsoclean": ("Also clean junk files", "Limpiar también archivos basura"),
"ram": ("Memory in use", "Memoria en uso"), "cpu": ("CPU load", "Carga de CPU"), "disk": ("Free disk space", "Disco libre"),
"st": ("Startup apps", "Apps de inicio"), "up": ("Uptime", "Tiempo encendido"), "score": ("Optimized", "Optimizado"),
"top": ("Top memory consumers", "Mayores consumidores de memoria"), "analyze": ("Analyze again", "Analizar de nuevo"),
"freeram": ("🧹 Free RAM", "🧹 Liberar RAM"),
"ramfreed": ("RAM freed: {f}.\nWindows refills it with cache as you work; the benefit is mainly before opening a heavy app or game.",
             "RAM liberada: {f}.\nWindows la vuelve a llenar con caché mientras trabajas; el beneficio es sobre todo antes de abrir un juego o app pesada."),
"blocked": ("Windows did not accept this change (a policy or security software may be blocking it).",
            "Windows no aceptó este cambio (una política o un antivirus puede estar bloqueándolo)."),
"undo": ("Undo all changes", "Deshacer todo"), "undoq": ("Restore everything FeatherWin changed?", "¿Restaurar todo lo que cambió FeatherWin?"),
"undone": ("Everything restored.", "Todo restaurado."),
"scan": ("Scan", "Escanear"), "cleansel": ("Clean selected", "Limpiar selección"), "found": ("Junk found", "Basura encontrada"),
"freed": ("Freed", "Liberado"), "toggle": ("Enable / Disable", "Activar / Desactivar"), "refresh": ("Refresh", "Actualizar"),
"name": ("Name", "Nombre"), "cmd": ("Command", "Comando"), "state": ("State", "Estado"), "impact": ("Impact", "Impacto"),
"on": ("Enabled", "Activado"), "off": ("Disabled", "Desactivado"), "heavy": ("High", "Alto"), "normal": ("Normal", "Normal"),
"busy": ("Working, please wait...", "Trabajando, espera..."),
"doneopt": ("Done: {n} optimizations applied, {f} of junk freed.\nRestart Windows for the full effect.",
            "Listo: {n} optimizaciones aplicadas, {f} de basura liberada.\nReinicia Windows para el efecto completo."),
"confirm": ("Apply the '{l}' optimizations? A restore point is created first and everything can be undone.",
            "¿Aplicar las optimizaciones '{l}'? Antes se crea un punto de restauración y todo se puede deshacer."),
"c_privacy": ("Privacy & telemetry", "Privacidad y telemetría"), "c_perf": ("Performance", "Rendimiento"),
"c_svc": ("Background services", "Servicios en segundo plano"),
"k_user_temp": ("User temporary files", "Archivos temporales del usuario"), "k_win_temp": ("Windows temporary files", "Archivos temporales de Windows"),
"k_wu": ("Windows Update download cache", "Caché de descargas de Windows Update"), "k_thumbs": ("Thumbnail cache", "Caché de miniaturas"),
"k_dumps": ("Crash dumps", "Volcados de errores"), "k_wer": ("Error reports", "Informes de errores"), "k_logs": ("System logs", "Registros del sistema"),
"k_do": ("Delivery Optimization cache", "Caché de Optimización de distribución"), "k_shader": ("GPU shader caches", "Cachés de shaders de GPU"),
"k_chrome": ("Chrome cache", "Caché de Chrome"), "k_edge": ("Edge cache", "Caché de Edge"), "k_brave": ("Brave cache", "Caché de Brave"),
"k_firefox": ("Firefox cache", "Caché de Firefox"), "k_recycle": ("Recycle Bin", "Papelera de reciclaje"),
}

L.update({
"hintro": ("Press 'Analyze PC'. It takes a few minutes and changes nothing until you press 'Fix & optimize'. Checked: network and internet, drives (SMART, wear, temperature), free space, file system, Windows system files, boot, RAM and hardware errors, drivers, startup programs, services, updates, antivirus, firewall, registry integrity, crash history and optimizations. FeatherWin fixes what it can by itself; for anything else it gives you a to-do list with buttons that open the exact place to fix it.",
           "Pulsa 'Analizar PC'. Tarda unos minutos y no cambia nada hasta que pulses 'Arreglar y optimizar'. Se revisa: red e internet, discos (SMART, desgaste, temperatura), espacio libre, sistema de archivos, archivos de Windows, arranque, RAM y errores de hardware, controladores, programas de inicio, servicios, actualizaciones, antivirus, firewall, integridad del registro, historial de fallos y optimizaciones. FeatherWin arregla solo todo lo que puede; para lo demás te da una lista de tareas con botones que abren el sitio exacto donde arreglarlo."),
"fixconfirm": ("FeatherWin will create a restore point, then fix everything marked AUTO-FIX: network, drivers (it downloads and installs missing drivers from Windows Update), system files, startup, services, security and optimizations. This can take 15+ minutes: keep the PC on and plugged in. Continue?",
               "FeatherWin creará un punto de restauración y arreglará todo lo marcado como AUTOMÁTICO: red, controladores (descarga e instala los que falten desde Windows Update), archivos del sistema, inicio, servicios, seguridad y optimizaciones. Puede tardar más de 15 minutos: deja el PC encendido y enchufado. ¿Continuar?"),
"sec_auto": ("FeatherWin will fix these by itself", "FeatherWin arreglará esto solo"),
"sec_manual": ("Your to-do list: FeatherWin cannot do these itself. Use the buttons to jump to the right place.",
               "Tu lista de tareas: FeatherWin no puede hacerlas solo. Usa los botones para ir al sitio exacto."),
"restartnow": ("🔄  Restart now", "🔄  Reiniciar ahora"), "restart": ("RESTART", "REINICIO"),
})

L.update({
"deep": ("Include deep Windows repair (DISM RestoreHealth + SFC /scannow + Defender quick scan). Takes 15-40 min, no restart.",
         "Incluir reparación profunda de Windows (DISM RestoreHealth + SFC /scannow + análisis rápido de Defender). Tarda 15-40 min, sin reiniciar."),
"fixconfirm": ("FeatherWin will create a restore point and fix everything marked AUTO-FIX. It will NOT restart your PC and will NOT schedule any repair at startup: everything runs now, while Windows is on. You can keep using the PC. Continue?",
               "FeatherWin creará un punto de restauración y arreglará todo lo marcado como AUTOMÁTICO. NO reiniciará tu PC ni programará reparaciones para el arranque: todo se hace ahora, con Windows encendido. Puedes seguir usando el PC. ¿Continuar?"),
"deepnote": ("\n\nThe deep repair is included, so this can take 15-40 minutes.", "\n\nLa reparación profunda está incluida, así que puede tardar de 15 a 40 minutos."),
"softrestart": ("Some changes finish at your next normal restart (a few seconds; nothing long is scheduled for startup).",
                "Algunos cambios terminan en tu próximo reinicio normal (unos segundos; no se programa nada largo para el arranque)."),
"restart": ("NEXT RESTART", "PRÓXIMO REINICIO"),
"doneopt": ("Done: {n} optimizations applied, {f} of junk freed.\nSome changes apply fully at your next normal restart.",
            "Listo: {n} optimizaciones aplicadas, {f} de basura liberada.\nAlgunos cambios se aplican del todo en tu próximo reinicio normal."),
})
