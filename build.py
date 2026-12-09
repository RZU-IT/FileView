import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "dist"
RESOURCES = ROOT / 'script/images'
ICON = RESOURCES if RESOURCES.is_file() else RESOURCES / "app_icon.ico"
command = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile",
           "--noconsole", "--noupx", "--name", 'RZU_FileView',
           "--icon", str(ICON), "--add-data", str(RESOURCES) + ";" + 'images',
           "--distpath", str(OUTPUT), "--workpath", str(ROOT / "build"),
           "--specpath", str(ROOT / "build"), *['--collect-all', 'customtkinter'], str(ROOT / 'script/py/fileview.py')]
subprocess.run(command, cwd=ROOT, check=True)
print(OUTPUT / ('RZU_FileView' + ".exe"))
