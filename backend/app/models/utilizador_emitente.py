from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import MasterBase


class UtilizadorEmitente(MasterBase):
    """
    Associação N:N entre Utilizador (que ainda vive no tenant) e Emitente.
    Ainda não é usada em runtime (o Utilizador está no tenant).
    Fica preparada para o Bloco 2c, quando o Utilizador passar para a master.
    """

    __tablename__ = "utilizador_emitente"
    __table_args__ = (
        UniqueConstraint("utilizador_id", "emitente_id", name="uq_utilizador_emitente"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    utilizador_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    emitente_id: Mapped[int] = mapped_column(
        ForeignKey("emitentes.id"), nullable=False, index=True
    )