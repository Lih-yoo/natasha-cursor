# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['natasha_cursor.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/chibi_base.png', 'assets'), ('assets/natasha.cur', 'assets'), ('assets/pose_point.png', 'assets'), ('assets/pose_sit.png', 'assets'), ('assets/pose_eat.png', 'assets'), ('assets/pose_butt.png', 'assets'), ('assets/pose_ball.png', 'assets'), ('assets/pose_snack.png', 'assets'), ('assets/pose_punch.png', 'assets'), ('assets/pose_cheer.png', 'assets'), ('assets/pose_watch.png', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='娜塔莎鼠标指针',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
