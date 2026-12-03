# backend/hooks/hook-jose.py
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

hiddenimports = collect_submodules('jose')
datas = collect_data_files('jose')