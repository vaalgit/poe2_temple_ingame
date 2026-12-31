"""啟動用。uv 環境裡的 pythonw.exe 其實會開黑色視窗，所以改由原版 pythonw.exe 執行這個檔案，再載入環境裡的套件。"""
import os
import runpy
import site
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
site.addsitedir(str(Path(os.environ.get("TEMPLE_OVERLAY_VENV") or ROOT / ".venv") / "Lib" / "site-packages"))
sys.path.insert(0, str(ROOT))
module = "temple_overlay"
if sys.argv[1:2] == ["panel"]:
    module = "temple_overlay.panel"
    del sys.argv[1]
runpy.run_module(module, run_name="__main__")
