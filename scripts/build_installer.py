"""Windows x64 / Python 3.12: py -3.12 scripts/build_installer.py"""
from pathlib import Path
import sys
import shutil
import tempfile
from uuid import NAMESPACE_URL, uuid5
import msilib as msi
from msilib import schema, sequence

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2.0.0"
APP = "NeteaseMusicArchive.exe"


def guid(key):
    value = uuid5(NAMESPACE_URL, "https://github.com/sevendumark/netease-music-archive/" + key)
    return "{" + str(value).upper() + "}"


def build(exe, guide, license_file, destination):
    if not msi.AMD64 or sys.version_info[:2] != (3, 12):
        raise SystemExit("请使用 Windows x64 Python 3.12。")
    files = [(APP, exe), ("INSTALL_GUI.md", guide), ("LICENSE.txt", license_file)]
    for _, path in files:
        if not path.is_file():
            raise SystemExit(f"缺少文件 {path}")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        temp = Path(tmp) / "setup.msi"
        db = msi.init_database(str(temp), schema, "Netease Music Archive",
                               guid("product/" + VERSION), VERSION, "sevendumark")
        add = lambda table, rows: msi.add_data(db, table, rows)
        add("Property", [("UpgradeCode", guid("upgrade")), ("INSTALLLEVEL", "1")])
        # Keep the standard installer sequences and omit dialogs that are not authored here.
        for table in sequence.tables:
            rows = [row for row in getattr(sequence, table) if row[2] > 0]
            add(table, rows)
        cab = msi.CAB("ArchiveFiles")
        root = msi.Directory(db, cab, None, "", "TARGETDIR", "SourceDir")
        local = msi.Directory(db, cab, root, "", "LocalAppDataFolder", ".")
        programs = msi.Directory(db, cab, local, "", "UserPrograms", "Programs")
        app = msi.Directory(db, cab, programs, "", "INSTALLDIR", "NETEAS~1|NeteaseMusicArchive")
        msi.Directory(db, cab, root, "", "ProgramMenuFolder", ".")
        feature = msi.Feature(db, "Main", "Desktop application", None, 1)
        for name, path in files:
            component = msi.make_id(name)
            app.start_component(component, feature, 0, name, guid("component/" + name))
            app.add_file(name, str(path.resolve()))
        add("Shortcut", [("StartMenu", "ProgramMenuFolder", "NETEAS~1|Netease Music Archive",
                          msi.make_id(APP), "Main", None, None, None, None, None, 1, "INSTALLDIR")])
        cab.commit(db)
        del root, local, programs, app, feature, db, add
        # Copy out of the private temporary directory so the release file inherits
        # the destination folder's Windows access permissions.
        staged = destination.with_name(destination.name + ".new")
        shutil.copyfile(temp, staged)
        staged.replace(destination)


if __name__ == "__main__":
    dist = ROOT / "dist"
    build(dist / APP, ROOT / "INSTALL_GUI.md", ROOT / "LICENSE",
          dist / f"NeteaseMusicArchive-{VERSION}-Windows-x64-Setup.msi")
