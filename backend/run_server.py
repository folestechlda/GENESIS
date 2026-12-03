import os
import shutil
import sys
import time
import signal
import threading
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parent

if getattr(sys, "frozen", False):
    _local = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Local")
    DATA_DIR = Path(_local) / "GenesisSGE" / "data"
else:
    DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

if getattr(sys, "frozen", False):
    seed_dir = BASE_DIR / "data"
    marker = DATA_DIR / ".migrado"
    if seed_dir.exists() and not marker.exists():
        try:
            for item in seed_dir.iterdir():
                destino = DATA_DIR / item.name
                if item.is_dir():
                    shutil.copytree(item, destino, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, destino)
            marker.write_text("ok", encoding="utf-8")
        except Exception as exc:
            try:
                print(f"[AVISO] Migração inicial falhou: {exc}", file=sys.stderr)
            except Exception:
                pass

(DATA_DIR / "uploads").mkdir(parents=True, exist_ok=True)
(DATA_DIR / "uploads" / "logotipos").mkdir(parents=True, exist_ok=True)
(DATA_DIR / "emitentes").mkdir(parents=True, exist_ok=True)

_log_file = DATA_DIR / "server.log"
try:
    _log_f = open(_log_file, "a", encoding="utf-8", buffering=1)
    sys.stdout = _log_f
    sys.stderr = _log_f
except Exception:
    pass

import uvicorn
from app.main import app as fastapi_app

HOSTS_FILE = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"
DOMINIO = "sge-faturacao"
PORTA = 8000


def _signal_handler(signum, frame):
    print(f"Sinal {signum} recebido, a encerrar servidor...")
    sys.exit(0)

signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)


def configurar_hosts() -> bool:
    try:
        if not HOSTS_FILE.exists():
            return False
        conteudo = HOSTS_FILE.read_text(encoding="utf-8", errors="ignore")
        if DOMINIO in conteudo:
            return True
        with open(HOSTS_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n127.0.0.1 {DOMINIO}\n")
        return True
    except Exception:
        return False


def _cleanup_children():
    try:
        import psutil
        current = psutil.Process(os.getpid())
        for child in current.children(recursive=True):
            child.terminate()
    except Exception:
        pass

import atexit
atexit.register(_cleanup_children)


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()

    print("=====================================")
    print("   SGE - GENESIS")
    print("=====================================")
    print(f"DATA_DIR: {DATA_DIR}")

    hosts_ok = configurar_hosts()

    # 1. CRIA A JANELA PRIMEIRO (main thread)
    import webview
    window = webview.create_window(
        "SGE - Sistema de Gestão Empresarial",
        "http://127.0.0.1:8000/login",
        width=940,
        height=540,
        min_size=(900, 500),
        text_select=True,
        confirm_close=True,
    )
    if window is None:
        print("ERRO: Falha ao criar janela webview")
        sys.exit(1)

    def center_window(w):
        try:
            w.move((w.screen.width - 940)//2, (w.screen.height - 540)//2)
        except: pass

    def on_loaded(w):
        try:
            center_window(w)
            w.evaluate_js("window.__NATIVE__ = true;")
        except: pass

    def check_login(w):
        try:
            r = w.evaluate_js("localStorage.getItem('genesis.token') && !window.__maximized ? 'max' : 'wait'")
            if r == 'max': w.maximize()
            else: w.set_timeout(lambda: check_login(w), 500)
        except: pass

    window.events.loaded += lambda w: (
        w.evaluate_js("window.__NATIVE__ = true;"),
        w.move((w.screen.width-940)//2, (w.screen.height-540)//2),
        w.set_timeout(lambda: check_login(w), 1000)
    )

    import threading
    import uvicorn
    from app.main import app as fastapi_app

    threading.Thread(target=lambda: uvicorn.run(fastapi_app, host="127.0.0.1", port=8000, log_level="warning", timeout_graceful_shutdown=5), daemon=True, name="Uvicorn").start()

    import urllib.request, time
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=1).close()
            break
        except: time.sleep(0.2)
    else: sys.exit(1)

    webview.start(debug=False)
    sys.exit(0)