# PyInstaller spec for MILO.exe (Windows). Build with: build_exe.bat
# One-folder build: MILO.exe + bundled frontend. The brain database and
# .env live next to the exe in MILO_Data / .env (writable, backable).
a = Analysis(
    ["MILO.py"],
    pathex=["backend"],
    binaries=[],
    datas=[("frontend", "frontend")],
    hiddenimports=["milo_brain", "milo_memory"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name="MILO", debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=True,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="MILO")
