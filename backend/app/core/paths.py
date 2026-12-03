import os
import sys
from pathlib import Path

# Pasta base (onde está o .exe ou o projeto em dev)
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parents[2]

# Pasta de dados gravavel
if getattr(sys, "frozen", False):
    # Em .exe: %LOCALAPPDATA%\GenesisSGE\data (gravavel sem UAC)
    _local = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Local")
    DATA_DIR = Path(_local) / "GenesisSGE" / "data"
else:
    # Em dev: ./data/ (junto ao backend)
    DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

# --- Subpastas ---
UPLOADS_DIR = DATA_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

LOGOS_DIR = UPLOADS_DIR / "logotipos"
LOGOS_DIR.mkdir(parents=True, exist_ok=True)

EMITENTES_DIR = DATA_DIR / "emitentes"
EMITENTES_DIR.mkdir(parents=True, exist_ok=True)

EXPORTS_DIR = DATA_DIR / "exports"
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

EDECL_DIR = EXPORTS_DIR / "edeclaracao"
EDECL_DIR.mkdir(parents=True, exist_ok=True)

SAFT_DIR = EXPORTS_DIR / "saft"
SAFT_DIR.mkdir(parents=True, exist_ok=True)

UPLOADS_EMITENTES_DIR = UPLOADS_DIR / "emitentes"
UPLOADS_EMITENTES_DIR.mkdir(parents=True, exist_ok=True)

EXPORTS_EMITENTES_DIR = EXPORTS_DIR / "emitentes"
EXPORTS_EMITENTES_DIR.mkdir(parents=True, exist_ok=True)

# Bases de dados
DB_PATH = DATA_DIR / "genesis.db"        # Legado
MASTER_DB_PATH = DATA_DIR / "master.db"