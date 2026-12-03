from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import MasterBase
from app.core.security import utcnow


class Emitente(MasterBase):
    """
    Registo "control plane" de um emitente (empresa que fatura).
    Os dados fiscais (morada, NUIT, logo, séries, etc.) vivem na
    base de dados própria do emitente (data/emitentes/{id}.db).

    Aqui só guardamos o mínimo para o dropdown e o roteamento.
    """

    __tablename__ = "emitentes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(200), nullable=False)
    nuit: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    db_filename: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )