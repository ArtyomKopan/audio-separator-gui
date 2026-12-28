# PyInstaller spec for the audio-separator GUI (one-dir mode).
# Models are downloaded at first run and are NOT bundled.
# ffmpeg is an external dependency and is NOT bundled.
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(ROOT, "src", "main.py")],
    pathex=[os.path.join(ROOT, "src")],
    binaries=[],
    datas=[
        (os.path.join(ROOT, "src", "app", "translations"), "app/translations"),
    ],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="audio-separator-gui",
    console=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="audio-separator-gui",
)
