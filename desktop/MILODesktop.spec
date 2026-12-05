# PyInstaller spec for MILODesktop.exe (Windows desktop pet).
# Build: python -m PyInstaller desktop\MILODesktop.spec
# The pet talks to the MILO server (MILO.exe / run.bat) on 127.0.0.1:8765.
a = Analysis(
    ["desktop/milo_desktop.py"],
    pathex=["desktop"],
    binaries=[],
    datas=[("desktop/milo-chameleon.png", ".")],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name="MILODesktop", debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="MILODesktop")
