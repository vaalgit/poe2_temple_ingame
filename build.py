"""做安裝檔：dist/temple-overlay-setup.exe（自己帶 Python，對方不用裝任何東西）。

用法：uv run python build.py
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
APP = OUT / "temple-overlay"
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "test", "idlelib", "tkinter", "turtledemo", "turtle.py", "ensurepip", "site-packages",
                              "tcl*.dll", "tk*.dll", "_tkinter.pyd", "_test*.pyd")
version = json.loads((ROOT / "version.json").read_text(encoding="utf-8"))["version"]

shutil.rmtree(APP, ignore_errors=True)
APP.mkdir(parents=True)
home, python = Path(sys.base_prefix), APP / "python"
python.mkdir()
for name in ("python.exe", "pythonw.exe", "python3.dll", f"python3{sys.version_info.minor}.dll", "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
    shutil.copy2(home / name, python)
for name in ("DLLs", "Lib"):
    shutil.copytree(home / name, python / name, ignore=SKIP)
packages = python / "Lib" / "site-packages"
wanted = subprocess.run(["uv", "export", "--no-dev", "--frozen", "--no-hashes", "--no-header"], cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8").stdout
subprocess.run(["uv", "pip", "install", "--quiet", "--no-deps", "--link-mode", "copy", "--python", sys.executable, "--target", str(packages), "-r", "-"],
               input=wanted, cwd=ROOT, check=True, text=True, encoding="utf-8", env={**os.environ, "UV_NO_PROGRESS": "1"})
shutil.rmtree(packages / "bin", ignore_errors=True)

for name in ("temple_overlay", "web", "vendor"):
    shutil.copytree(ROOT / name, APP / name, ignore=shutil.ignore_patterns("__pycache__", "*.test.mjs"))
for name in ("run.pyw", "version.json", "settings.default.json", "LICENSE", "README.md"):
    shutil.copy2(ROOT / name, APP)

info = OUT / "info.cs"
info.write_text(f"""using System.Reflection;
[assembly: AssemblyTitle("神廟浮窗")] [assembly: AssemblyProduct("神廟浮窗")]
[assembly: AssemblyVersion("{version}.0")] [assembly: AssemblyFileVersion("{version}.0")]
""", encoding="utf-8")


def compile_exe(target: Path, *more: str) -> None:
    """Windows 內建的 C# 編譯器，不用另外安裝。"""
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(csc), "/nologo", "/target:winexe", "/platform:x64", "/optimize", "/codepage:65001", f"/out:{target}", f"/win32icon:{ROOT / 'web' / 'icon.ico'}",
                    "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll", *more, str(ROOT / "installer" / "Setup.cs"), str(info)], check=True)


compile_exe(APP / "uninstall.exe")
payload = OUT / "payload.zip"
with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as out:
    for file in sorted(p for p in APP.rglob("*") if p.is_file()):
        out.write(file, file.relative_to(APP))
setup = OUT / "temple-overlay-setup.exe"
compile_exe(setup, f"/resource:{payload},payload.zip")
payload.unlink()
info.unlink()
print(setup, f"{setup.stat().st_size / 1e6:.1f} MB")
