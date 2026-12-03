"""
Sync Engine - Offline-first, Online-ready
=========================================
Estrutura base para sincronização futura com servidor remoto.
- Mantém compatibilidade total com modo offline
- Preparado para: multi-dispositivo, backup cloud, colaboração
- Não bloqueia funcionalidade atual
"""

from __future__ import annotations
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional
from uuid import uuid4

from sqlalchemy import Column, DateTime, String, Text, Integer, Boolean, Index
from sqlalchemy.orm import Session

from app.core.database import Base


# =====================================================================
# Modelo local de operações pendentes (outbox pattern)
# =====================================================================

class SyncStatus(str, Enum):
    PENDING = "pending"       # Nova, aguarda envio
    SYNCING = "syncing"       # A ser enviada
    DONE = "done"             # Confirmada pelo servidor
    CONFLICT = "conflict"     # Conflito detectado
    ERROR = "error"           # Erro permanente


class SyncOperationType(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    BATCH = "batch"           # Operação composta


@dataclass
class SyncOperation:
    """Representa uma operação a sincronizar."""
    id: str = field(default_factory=lambda: str(uuid4()))
    entity_type: str = ""           # ex: "documento", "cliente"
    entity_id: str = ""             # ID local
    operation: SyncOperationType = SyncOperationType.CREATE
    payload: dict = field(default_factory=dict)  # Dados completos (para create/update)
    tenant_id: int = 1
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: SyncStatus = SyncStatus.PENDING
    retry_count: int = 0
    last_error: str = ""
    server_id: str = ""             # ID no servidor (após sync)
    vector_clock: dict = field(default_factory=dict)  # Para resolução de conflitos


class SyncOutbox(Base):
    """Tabela local de operações pendentes (outbox pattern)."""
    __tablename__ = "sync_outbox"

    id = Column(String(36), primary_key=True)  # UUID
    entity_type = Column(String(64), nullable=False, index=True)
    entity_id = Column(String(64), nullable=False, index=True)
    operation = Column(String(16), nullable=False)
    payload = Column(Text, nullable=False)  # JSON
    tenant_id = Column(Integer, nullable=False, default=1, index=True)
    status = Column(String(16), nullable=False, default=SyncStatus.PENDING.value, index=True)
    retry_count = Column(Integer, nullable=False, default=0)
    last_error = Column(Text, nullable=False, default="")
    server_id = Column(String(64), nullable=False, default="", index=True)
    vector_clock = Column(Text, nullable=False, default="{}")  # JSON
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_sync_outbox_tenant_status", "tenant_id", "status"),
        Index("ix_sync_outbox_entity", "entity_type", "entity_id"),
    )

    def to_operation(self) -> SyncOperation:
        return SyncOperation(
            id=self.id,
            entity_type=self.entity_type,
            entity_id=self.entity_id,
            operation=SyncOperationType(self.operation),
            payload=json.loads(self.payload) if self.payload else {},
            tenant_id=self.tenant_id,
            created_at=self.created_at,
            updated_at=self.updated_at,
            status=SyncStatus(self.status),
            retry_count=self.retry_count,
            last_error=self.last_error,
            server_id=self.server_id,
            vector_clock=json.loads(self.vector_clock) if self.vector_clock else {},
        )

    @staticmethod
    def from_operation(op: SyncOperation) -> "SyncOutbox":
        return SyncOutbox(
            id=op.id,
            entity_type=op.entity_type,
            entity_id=op.entity_id,
            operation=op.operation.value,
            payload=json.dumps(op.payload, ensure_ascii=False),
            tenant_id=op.tenant_id,
            status=op.status.value,
            retry_count=op.retry_count,
            last_error=op.last_error,
            server_id=op.server_id,
            vector_clock=json.dumps(op.vector_clock, ensure_ascii=False),
            created_at=op.created_at,
            updated_at=op.updated_at,
        )


# =====================================================================
# Sync Manager - Interface assíncrona
# =====================================================================

class SyncManager:
    """
    Gerencia fila de sincronização (outbox).
    - Não bloqueia operações locais
    - Processa em background
    - Respeita ordem por entidade
    """

    def __init__(
        self,
        db_session_factory: Callable[[], Session],
        tenant_id: int = 1,
        batch_size: int = 50,
        max_retries: int = 5,
        retry_backoff: float = 2.0,  # segundos, exponencial
    ):
        self._db_factory = db_session_factory
        self._tenant_id = tenant_id
        self._batch_size = batch_size
        self._max_retries = max_retries
        self._retry_backoff = retry_backoff
        self._running = False
        self._callbacks: dict[str, list[Callable]] = {
            "on_operation_queued": [],
            "on_operation_synced": [],
            "on_operation_failed": [],
            "on_conflict": [],
        }

    def register_callback(self, event: str, fn: Callable):
        if event in self._callbacks:
            self._callbacks[event].append(fn)

    def _emit(self, event: str, *args, **kwargs):
        for fn in self._callbacks.get(event, []):
            try:
                fn(*args, **kwargs)
            except Exception:
                pass  # callbacks não quebram sync

    # -----------------------------------------------------------------
    # API pública - chamada pelo código de negócio
    # -----------------------------------------------------------------

    def enqueue_create(self, entity_type: str, entity_id: str, payload: dict) -> str:
        return self._enqueue(entity_type, entity_id, SyncOperationType.CREATE, payload)

    def enqueue_update(self, entity_type: str, entity_id: str, payload: dict) -> str:
        return self._enqueue(entity_type, entity_id, SyncOperationType.UPDATE, payload)

    def enqueue_delete(self, entity_type: str, entity_id: str) -> str:
        return self._enqueue(entity_type, entity_id, SyncOperationType.DELETE, {})

    def _enqueue(self, entity_type: str, entity_id: str, op_type: SyncOperationType, payload: dict) -> str:
        op = SyncOperation(
            entity_type=entity_type,
            entity_id=entity_id,
            operation=op_type,
            payload=payload,
            tenant_id=self._tenant_id,
        )
        with self._db_factory() as db:
            row = SyncOutbox.from_operation(op)
            db.add(row)
            db.commit()
        self._emit("on_operation_queued", op)
        return op.id

    # -----------------------------------------------------------------
    # Processamento (chamado periodicamente em background)
    # -----------------------------------------------------------------

    def process_pending(self, push_fn: Optional[Callable[[list[SyncOperation]], dict[str, Any]]] = None) -> int:
        """
        Processa operações pendentes.
        push_fn: função que envia batch para servidor remoto.
                 Deve retornar dict {op_id: server_id} para operações bem-sucedidas.
                 Se None, apenas marca como DONE (modo offline-only).
        """
        with self._db_factory() as db:
            pending = db.query(SyncOutbox).filter(
                SyncOutbox.tenant_id == self._tenant_id,
                SyncOutbox.status.in_([SyncStatus.PENDING.value, SyncStatus.ERROR.value]),
                SyncOutbox.retry_count < self._max_retries,
            ).order_by(SyncOutbox.created_at).limit(self._batch_size).all()

            if not pending:
                return 0

            ops = [row.to_operation() for row in pending]

            # Modo offline-only: apenas marca como done localmente
            if push_fn is None:
                for row in pending:
                    row.status = SyncStatus.DONE.value
                    row.updated_at = datetime.now(timezone.utc)
                db.commit()
                for op in ops:
                    self._emit("on_operation_synced", op)
                return len(ops)

            # Modo online: tenta enviar
            try:
                results = push_fn(ops)
                now = datetime.now(timezone.utc)
                for row in pending:
                    server_id = results.get(row.id)
                    if server_id:
                        row.status = SyncStatus.DONE.value
                        row.server_id = server_id
                        row.updated_at = now
                        self._emit("on_operation_synced", row.to_operation())
                    else:
                        row.status = SyncStatus.ERROR.value
                        row.retry_count += 1
                        row.last_error = "Server did not return ID"
                        row.updated_at = now
                        self._emit("on_operation_failed", row.to_operation())
                db.commit()
            except Exception as e:
                now = datetime.now(timezone.utc)
                for row in pending:
                    row.status = SyncStatus.ERROR.value
                    row.retry_count += 1
                    row.last_error = str(e)[:500]
                    row.updated_at = now
                    self._emit("on_operation_failed", row.to_operation())
                db.commit()
                return 0

            return len(ops)

    def get_pending_count(self) -> int:
        with self._db_factory() as db:
            return db.query(SyncOutbox).filter(
                SyncOutbox.tenant_id == self._tenant_id,
                SyncOutbox.status.in_([SyncStatus.PENDING.value, SyncStatus.ERROR.value]),
            ).count()

    def get_failed_operations(self) -> list[SyncOperation]:
        with self._db_factory() as db:
            rows = db.query(SyncOutbox).filter(
                SyncOutbox.tenant_id == self._tenant_id,
                SyncOutbox.status == SyncStatus.ERROR.value,
                SyncOutbox.retry_count >= self._max_retries,
            ).all()
            return [r.to_operation() for r in rows]

    def retry_failed(self, op_id: str) -> bool:
        with self._db_factory() as db:
            row = db.query(SyncOutbox).filter(
                SyncOutbox.id == op_id,
                SyncOutbox.tenant_id == self._tenant_id,
            ).first()
            if row and row.status == SyncStatus.ERROR.value:
                row.status = SyncStatus.PENDING.value
                row.retry_count = 0
                row.last_error = ""
                row.updated_at = datetime.now(timezone.utc)
                db.commit()
                return True
            return False


# =====================================================================
# Factory para integração fácil
# =====================================================================

_sync_manager_instance: Optional[SyncManager] = None


def get_sync_manager(
    db_session_factory: Callable[[], Session],
    tenant_id: int = 1,
) -> SyncManager:
    global _sync_manager_instance
    if _sync_manager_instance is None:
        _sync_manager_instance = SyncManager(db_session_factory, tenant_id)
    return _sync_manager_instance


def reset_sync_manager():
    global _sync_manager_instance
    _sync_manager_instance = None