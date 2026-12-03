#!/usr/bin/env python
"""
Genesis Native - Versão final limpa e funcional
"""
import os
import sys
import time
import threading
import logging
from pathlib import Path
import multiprocessing
multiprocessing.freeze_support()

# ===== LOGGING =====
LOG_FILE = Path(os.environ.get("TEMP", ".")) / "genesis_debug.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(Path(os.environ.get("TEMP", ".")) / "genesis_debug.log", encoding="utf-8", mode="w"),
    ]
)
logger = logging.getLogger(__name__)

# ===== IMPORTS =====
import os
import sys
import time
import threading
import urllib.request
from pathlib import Path

# Config paths
FROZEN = getattr(sys, 'frozen', False)
MEIPASS = getattr(sys, '_MEIPASS', '')  # pyright: ignore[reportAttributeAccessIssue]
BASE_DIR = Path(sys._MEIPASS) if FROZEN and hasattr(sys, '_MEIPASS') else Path(__file__).resolve().parent  # pyright: ignore[reportAttributeAccessIssue]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Imports pesados
import uvicorn
from app.main import app as fastapi_app

# ===== FASTAPI SERVER =====
class FastAPIServer:
    def __init__(self, app, host="127.0.0.1", port=8000):
        self.app = app
        self.host = host
        self.port = port
        self.server = None
        self.thread = None
        self._started = threading.Event()
        self._error = None

    def run(self):
        config = uvicorn.Config(self.app, host="127.0.0.1", port=8000, log_level="info", access_log=False)
        self.server = uvicorn.Server(config)
        self._started.set()
        self.server.run()

    def start(self):
        self.thread = threading.Thread(target=self.run, name="FastAPI", daemon=False)
        self.thread.start()
        if not self._started.wait(timeout=10):
            raise RuntimeError("FastAPI timeout starting")
        if not self.thread.is_alive():
            raise RuntimeError("FastAPI thread died")

    def wait_ready(self, url: str, timeout: int = 15) -> bool:
        start = time.time()
        while time.time() - start < timeout:
            try:
                urllib.request.urlopen(url, timeout=1).close()
                return True
            except Exception:
                time.sleep(0.3)
        return False

    def shutdown(self):
        if self.server:
            self.server.should_exit = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)


def find_frontend() -> Path | None:
    if getattr(sys, 'frozen', False):
        base = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(sys.executable).parent  # pyright: ignore[reportAttributeAccessIssue]
        candidates = [base / "frontend_dist", Path(sys.executable).parent / "frontend_dist"]
    else:
        base = Path(__file__).resolve().parent
        candidates = [base.parent / "frontend" / "dist", base.parent / "frontend_dist"]

    for c in candidates:
        if c.exists() and (c / "index.html").exists():
            return c
    return None


def show_error(title: str, msg: str):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, msg[:2000], title, 0x10)
    except Exception:
        pass


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(Path(os.environ.get("TEMP", ".")) / "genesis_debug.log", encoding="utf-8", mode="w"),
        ]
    )
    logger = logging.getLogger(__name__)

    logger.info("=== GENESIS START ===")
    logger.info(f"Frozen: {getattr(sys, 'frozen', False)}")
    logger.info(f"Exe: {sys.executable}")

    try:
        from app.main import app as fastapi_app
    except Exception as e:
        show_error("Genesis Error", f"Import app: {e}")
        return 1

    fastapi_server = None
    try:
        # 1. FastAPI
        fastapi_server = FastAPIServer(fastapi_app)
        fastapi_server.start()

        if not fastapi_server.wait_ready("http://127.0.0.1:8000/api/health", timeout=15):
            raise RuntimeError("Backend timeout")

        # 2. Frontend
        frontend_dir = None
        if getattr(sys, 'frozen', False):
            base = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(sys.executable).parent  # pyright: ignore[reportAttributeAccessIssue]
            for c in [base / "frontend_dist", Path(sys.executable).parent / "frontend_dist"]:
                if c.exists() and (c / "index.html").exists():
                    frontend_dir = c
                    break
        else:
            base = Path(__file__).resolve().parent
            for c in [base.parent / "frontend" / "dist", base.parent / "frontend_dist"]:
                if c.exists() and (c / "index.html").exists():
                    frontend_dir = c
                    break

        if not frontend_dir:
            raise FileNotFoundError("Frontend não encontrado")

        # 3. WebView
        import webview
        window = webview.create_window("Genesis SGE", "http://127.0.0.1:8000", width=1366, height=850, min_size=(1024, 768))
        if window is None:
            raise RuntimeError("webview.create_window returned None")

        def on_loaded():
            try:
                window.evaluate_js("window.__NATIVE__ = true;")
            except Exception:
                pass
        window.events.loaded += on_loaded

        webview.start(debug=False)
        return 0

    except Exception as e:
        logging.getLogger(__name__).exception("Fatal error")
        show_error("Genesis Fatal Error", f"{e}\n\nLog: %TEMP%\\genesis_debug.log")
        return 1
    finally:
        pass

    return 0


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    sys.exit(main())