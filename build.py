"""从项目根目录执行 py build.py，生成独立 Windows 程序。"""
from pathlib import Path
import subprocess
import sys


def main():
    if sys.platform != "win32":
        raise SystemExit("请在 Windows 上运行本脚本。")
    root = Path(__file__).resolve().parent
    build = root / "build" / "gui"
    build.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
                    "-r", str(root / "requirements.txt"), "customtkinter>=5.2,<6",
                    "pyinstaller>=6,<7"], check=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--onefile", "--windowed",
        "--name", "NeteaseMusicArchive", "--specpath", str(build),
        "--workpath", str(build / "work"), "--distpath", str(root / "dist"),
        "--collect-data", "customtkinter", "--add-data", f"{root / 'LICENSE'};.", str(root / "src" / "gui.py"),
    ], cwd=root, check=True)
    print(f"打包完成：{root / 'dist' / 'NeteaseMusicArchive.exe'}")


if __name__ == "__main__":
    main()
