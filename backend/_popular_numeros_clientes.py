from sqlalchemy import func

from app.core.database import SessionLocal
from app.models.cliente import Cliente


def main():
    with SessionLocal() as db:
        sem_numero = (
            db.query(Cliente)
            .filter(Cliente.numero.is_(None))
            .order_by(Cliente.criado_em, Cliente.id)
            .all()
        )
        if not sem_numero:
            print("Todos os clientes ja tem numero.")
            return

        ultimo = db.query(func.max(Cliente.numero)).scalar() or 0
        for i, c in enumerate(sem_numero, start=1):
            c.numero = int(ultimo) + i
            print(f"  {c.nome[:40]:40s} -> CLI{c.numero:05d}")
        db.commit()
        print(f"\n{len(sem_numero)} clientes numerados.")


if __name__ == "__main__":
    main()