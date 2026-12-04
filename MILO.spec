# PyInstaller spec for MILO.exe (Windows). Build with: build_exe.bat
# One-folder build: MILO.exe + bundled frontend. The brain database and
# .env live next to the exe in MILO_Data / .env (writable, backable).
from PyInstaller.utils.hooks import collect_submodules

a = Analysis(
    ["MILO.py"],
    pathex=["backend"],
    binaries=[],
    # The whole frontend folder is bundled as-is, which includes
    # frontend/models/ (face-api.js age-estimation weights) and
    # frontend/js/age.js — no separate datas entry is needed for them.
    datas=[("frontend", "frontend")],
    # edge_tts powers /api/tts (neural voices); its submodules are loaded
    # dynamically, so collect them explicitly or the exe loses TTS.
    hiddenimports=["milo_brain", "milo_memory"] + collect_submodules("edge_tts"),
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
