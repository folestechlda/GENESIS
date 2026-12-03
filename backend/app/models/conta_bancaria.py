from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utcnow


class ContaBancaria(Base):
    __tablename__ = "contas_bancarias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    empresa_id: Mapped[int] = mapped_column(
        ForeignKey("empresas.id"), nullable=False, index=True
    )
    banco: Mapped[str] = mapped_column(String(100), nullable=False)
    titular: Mapped[str] = mapped_column(String(200), nullable=False)
    conta: Mapped[str] = mapped_column(String(50), nullable=False)
    nib: Mapped[str | None] = mapped_column(String(30), nullable=True)
    swift: Mapped[str | None] = mapped_column(String(11), nullable=True)
    principal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, nullable=False
    )

    empresa = relationship("Empresa", back_populates="contas_bancarias")