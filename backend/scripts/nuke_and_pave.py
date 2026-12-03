import sqlite3
import sys
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
DB = Path(__file__).resolve().parents[1] / "data" / "emitentes" / "2.db"

USERNAME = "admin"
PASSWORD = "admin"

client = httpx.Client(timeout=httpx.Timeout(60.0))


def main() -> None:
    print("== Login ==")
    r = client.post(f"{BASE}/api/auth/login", data={"username": USERNAME, "password": PASSWORD})
    if r.status_code != 200:
        print(f"  ERRO {r.status_code}: {r.text}")
        sys.exit(1)
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("  OK")

    print("\n== Apagar emitente #2 ==")
    r = client.delete(f"{BASE}/api/emitentes/2", headers=headers)
    print(f"  DELETE -> {r.status_code}")
    print(f"  2.db existe? {DB.exists()}")

    print("\n== Criar emitente #2 (vai esperar até 60s) ==")
    t0 = time.time()
    try:
        r = client.post(
            f"{BASE}/api/emitentes",
            headers=headers,
            json={"nome": "Empresa Teste", "nuit": "999999999"},
        )
    except httpx.ReadTimeout:
        print(f"  TIMEOUT após {time.time() - t0:.1f}s. Backend NAO respondeu.")
        print("  -> Cola o log do uvicorn (terminal onde o --reload está a correr).")
        sys.exit(1)
    dt = time.time() - t0
    print(f"  POST -> {r.status_code}  ({dt:.1f}s)")
    if r.status_code not in (200, 201):
        print(f"  ERRO: {r.text}")
        sys.exit(1)
    data = r.json()
    print(f"  id={data['id']}  db={data['db_filename']}")

    print("\n== Contadores ==")
    if not DB.exists():
        print(f"  ERRO: {DB} não existe")
        sys.exit(1)
    c = sqlite3.connect(str(DB))
    try:
        for t in ("empresas", "series", "impostos", "moedas",
                  "metodos_pagamento", "unidades", "clientes"):
            n = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"  {t:20s}: {n}")
    finally:
        c.close()


if __name__ == "__main__":
    main()