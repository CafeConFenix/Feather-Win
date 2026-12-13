# 🪶 FeatherWin
Safe, deep Windows 10/11 optimizer with a modern GUI (English / Español, 3 themes). No external dependencies.

- **Health check:** one *Analyze PC* button scans drive health (SMART), free space, file-system errors, Windows system files (DISM), boot configuration, startup entries, essential services, updates/UAC, antivirus/firewall, registry integrity (shell/logon hijacks), drivers, crash history and virtual memory. Then one *Fix & optimize everything* button repairs it all (restore point first) and re-checks.
- Also checks network/internet (DNS, proxy, adapters), RAM tests and hardware errors (WHEA), SSD wear/temperature and drivers (installs missing ones from Windows Update). Anything it cannot fix goes into a to-do list with buttons that open the exact Windows page.
- **Dashboard:** live RAM/CPU/disk/startup/uptime, top memory users, *Free RAM*, one-click *Optimize now* with 3 levels (Safe / Balanced / Aggressive).
- **Optimize:** 24 toggles (privacy, telemetry tasks, performance, services), each showing its real state and individually reversible.
- **Cleaner:** temp files, Windows Update cache, thumbnails, crash dumps, logs, shader caches, browser caches, Recycle Bin.
- **Startup:** registry Run keys + Startup folders, sortable, reversible.
- Never touches Windows Update, Defender, Store, the shell or visual effects. Backup in `%APPDATA%\FeatherWin\backup.json`.

## Portable use
`FeatherWin.exe` is a single self-contained file: nothing to install, Python not required. The installer is optional.

## Run from source
`py run.py` (Windows, Python 3.9+)

## Build exe + installer locally
Double-click `build.bat` (needs Python; Inno Setup 6 optional). Output in `dist\`.

## Build on GitHub (automatic releases)
```
git init && git add . && git commit -m "FeatherWin"
git branch -M main && git remote add origin https://github.com/CafeConFenix/Feather-Win.git && git push -u origin main
```
From then on, every push to `main` that changes the program builds `FeatherWin.exe` (portable), `FeatherWin-Setup.exe` and `SHA256SUMS.txt`
and publishes them as a new GitHub Release by itself (tag `v<version>-build<N>`). Bump `__version__` in `featherwin/__init__.py` for a new version number.
To publish a new base version, first update `__version__` in `featherwin/__init__.py`, commit and push it to `main`; the workflow publishes a tag in the form `v<version>-build<N>`. The current source version is `2.0.0`. You can also run *Build and Release* manually from the Actions tab. Avoid pushing a different exact-version tag unless the source version and installer metadata have been updated together.

MIT licensed (see LICENSE). Use at your own risk: FeatherWin changes Windows settings, so create a restore point first (it does this automatically).
