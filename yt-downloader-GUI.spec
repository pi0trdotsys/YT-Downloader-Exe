# -*- mode: python ; coding: utf-8 -*-
# Cross-platform PyInstaller spec: one-file exe on Windows/Linux, .app bundle on macOS.
import sys

is_win = sys.platform == 'win32'
is_mac = sys.platform == 'darwin'

a = Analysis(
    ['yt-downloader-GUI.py'],
    pathex=[],
    binaries=[],
    datas=[('yt_2.ico', '.')] if is_win else [],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe_args = dict(
    name='yt-downloader-GUI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=not is_mac,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['yt_2.ico'] if is_win else None,
)

if is_mac:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, **exe_args)
    coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False,
                   name='yt-downloader-GUI')
    app = BUNDLE(coll, name='YT Downloader.app',
                 bundle_identifier='com.pi0trdotsys.ytdownloader',
                 info_plist={'NSHighResolutionCapable': True})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], upx_exclude=[],
              runtime_tmpdir=None, **exe_args)
