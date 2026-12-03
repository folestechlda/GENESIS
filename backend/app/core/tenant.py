"""
Gestor de engines/conexões por emitente (multi-tenant).

Cada emitente tem o seu próprio ficheiro SQLite em data/emitentes/{id}.db.
Este módulo mantém um cache de engines para evitar recriar conexões.

No Bloco 2, `get_db()` em database.py passa a usar
`registry.session(emitente_id)`.
"""
from pathlib import Path
from threading import Lock

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.paths import EMITENTES_DIR


class EngineRegistry:
    def __init__(self, root: Path = EMITENTES_DIR):
        self._root = root
        self._root.mkdir(parents=True, exist_ok=True)
        self._engines: dict[int, Engine] = {}
        self._lock = Lock()

    def _db_path(self, emitente_id: int) -> Path:
        return self._root / f"{emitente_id}.db"

    def exists(self, emitente_id: int) -> bool:
        return self._db_path(emitente_id).exists()

    def get_engine(self, emitente_id: int) -> Engine:
        if emitente_id in self._engines:
            return self._engines[emitente_id]
        with self._lock:
            if emitente_id in self._engines:
                return self._engines[emitente_id]
            path = self._db_path(emitente_id)
            eng = create_engine(
                f"sqlite:///{path}",
                connect_args={"check_same_thread": False},
                future=True,
            )
            self._engines[emitente_id] = eng
            return eng

    def session(self, emitente_id: int) -> Session:
        return sessionmaker(
            bind=self.get_engine(emitente_id),
            autocommit=False,
            autoflush=False,
        )()

    def dispose(self, emitente_id: int) -> None:
        eng = self._engines.pop(emitente_id, None)
        if eng is not None:
            eng.dispose()

    def list_tenant_ids(self) -> list[int]:
        ids: list[int] = []
        for f in self._root.glob("*.db"):
            try:
                ids.append(int(f.stem))
            except ValueError:
                continue
        return sorted(ids)


registry = EngineRegistry()