# Run once: adds a "Privacy Requests" icon (Desktop + Start menu / app menu / Applications).
# The icon always opens the newest PrivacyRequests_v* folder.
# Windows: double-click this file.  Mac / Linux: run  python3 Make_Icon.pyw  in this folder.
import os, shutil, stat, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
parent = here.parent
for f in ("Launch_PrivacyRequests.pyw", "PrivacyRequests.ico", "PrivacyRequests.png"):
    shutil.copy2(here / f, parent / f)
launcher = parent / "Launch_PrivacyRequests.pyw"
home = Path.home()

if sys.platform == "win32":
    pyw = Path(sys.executable).with_name("pythonw.exe")
    env = dict(os.environ, PR_T=str(pyw), PR_A='"' + str(launcher) + '"',
               PR_W=str(parent), PR_I=str(parent / "PrivacyRequests.ico"))
    ps = ("$w=New-Object -ComObject WScript.Shell;"
          "foreach($f in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){"
          "$s=$w.CreateShortcut((Join-Path $f 'Privacy Requests.lnk'));"
          "$s.TargetPath=$env:PR_T;$s.Arguments=$env:PR_A;$s.WorkingDirectory=$env:PR_W;"
          "$s.IconLocation=$env:PR_I;$s.Save()}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

elif sys.platform == "darwin":
    # a small .app in ~/Applications, plus a link to it on the Desktop
    app = home / "Applications" / "Privacy Requests.app"
    macos = app / "Contents" / "MacOS"
    macos.mkdir(parents=True, exist_ok=True)
    run = macos / "run"
    run.write_text(f'#!/bin/bash\ncd "{parent}"\nexec "{sys.executable}" "{launcher}"\n')
    run.chmod(run.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    (app / "Contents" / "Info.plist").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict>'
        '<key>CFBundleName</key><string>Privacy Requests</string>'
        '<key>CFBundleExecutable</key><string>run</string>'
        '<key>CFBundlePackageType</key><string>APPL</string></dict></plist>\n')
    link = home / "Desktop" / "Privacy Requests.app"
    if not link.exists():
        link.symlink_to(app)

else:
    entry = ("[Desktop Entry]\nType=Application\nName=Privacy Requests\n"
             f'Exec="{sys.executable}" "{launcher}"\nPath={parent}\n'
             f"Icon={parent / 'PrivacyRequests.png'}\nTerminal=false\nCategories=Utility;\n")
    for folder in (home / ".local/share/applications", home / "Desktop"):
        if folder.exists() or folder.name == "applications":
            folder.mkdir(parents=True, exist_ok=True)
            f = folder / "privacy-requests.desktop"
            f.write_text(entry)
            f.chmod(f.stat().st_mode | stat.S_IXUSR)
