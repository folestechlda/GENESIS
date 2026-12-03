# -*- mode: python ; coding: utf-8 -*-
# Spec para build nativo (PyWebView + FastAPI + Frontend buildado)
from PyInstaller.utils.hooks import collect_all

# 1. Dados a incluir
datas = [
    ('app', 'app'),
    ('alembic', 'alembic'),
    ('alembic.ini', '.'),
    # Frontend buildado (já copiado para backend/frontend_dist pelo build_native.ps1)
    ('frontend_dist', 'frontend_dist'),
]

binaries = []
hiddenimports = [
    'pydantic.deprecated.decorator',
    'webview',
    'webview.platforms.edgechromium',
    'webview.platforms.winforms',
]

# PIL / Pillow - coleta TUDO automaticamente
tmp = collect_all('PIL')
datas += tmp[0]
binaries += tmp[1]
hiddenimports += tmp[2]

# Coleta dependências pesadas
for pkg in [
    'fastapi', 'uvicorn', 'pydantic', 'pydantic_settings',
    'sqlalchemy', 'passlib', 'bcrypt', 'reportlab', 'qrcode',
    'jose', 'multipart', 'cryptography', 'openpyxl', 'email_validator',
    'argon2', 'watchfiles', 'httpx', 'starlette', 'anyio',
]:
    try:
        tmp = collect_all(pkg)
        datas += tmp[0]
        binaries += tmp[1]
        hiddenimports += tmp[2]
    except Exception:
        pass

# PyWebView (WebView2 no Windows, não precisa CEF)
for pkg in ['webview']:
    try:
        tmp = collect_all(pkg)
        datas += tmp[0]
        binaries += tmp[1]
        hiddenimports += tmp[2]
    except Exception:
        pass


a = Analysis(
    ['run_server.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'matplotlib', 'numpy', 'pandas', 'scipy',
        'cv2', 'jupyter', 'notebook', 'IPython',
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Genesis',
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # Janela nativa, sem consola
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icone.ico'],
)