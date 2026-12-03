import json
import os
from datetime import date, datetime
from typing import cast

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from app.core.paths import DATA_DIR

LICENCA_PATH = DATA_DIR / "licenca.lic"
PUBLIC_KEY_PATH = DATA_DIR / "public_key.pem"

PUBLIC_KEY_PEM = b"""-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAvGwnaS6oWcZ6K1FUKM2x
gvAcLl8pdVJFXDDq5MTSBBbSgME3cmYW3ggJwbD5PgmHZcpV40BGv8um8IXnoAAU
q60tUlrsZ1gAa59Zlhw02trcLMfyDrLlbOEJGB77Zn3Yb4S/O9A69lFN37pVAyXx
KsH4APa0lc/oQZpoe2ZKPxOA3N1CEdqv6EFPhq1SQ2xw0jtJal0kVEhwBYzkCQ/F
sWRGUoj4XQx4+s2cBfuAK7/d+lJ7O8IfU3JYtcCslOjjqoGpbEPfLdAlEbTxNBaQ
Dmkde84d0fjrGs3LUT5OAyIBCnmEYMuVDUdFAwbXtX0yM5QQxmua6gPc6E1jrfOL
ewIDAQAB
-----END PUBLIC KEY-----"""


def _obter_chave_publica() -> rsa.RSAPublicKey:
    if PUBLIC_KEY_PATH.exists():
        key = serialization.load_pem_public_key(PUBLIC_KEY_PATH.read_bytes())
    else:
        key = serialization.load_pem_public_key(PUBLIC_KEY_PEM)
    return cast(rsa.RSAPublicKey, key)


def obter_status_licenca() -> dict:
    # --- ATALHO PARA TESTES ---
    if os.getenv("TESTING") == "1":
        return {
            "status": "ativa",
            "cliente": "Ambiente de Testes",
            "nuit": "000000000",
            "validade": "2099-12-31",
        }
    # --- FIM DO ATALHO ---

    if not LICENCA_PATH.exists():
        return {"status": "ausente", "cliente": "Modo de Demonstração", "validade": None}

    try:
        conteudo = LICENCA_PATH.read_bytes()
        chave_publica = _obter_chave_publica()

        partes = conteudo.split(b"\n", 1)
        if len(partes) != 2:
            return {"status": "invalida", "cliente": "Licença Corrompida", "validade": None}

        assinatura, payload = partes

        chave_publica.verify(
            bytes.fromhex(assinatura.decode("utf-8")),
            payload,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

        dados = json.loads(payload.decode("utf-8"))
        validade = datetime.strptime(dados["validade"], "%Y-%m-%d").date()
        hoje = date.today()

        if validade < hoje:
            return {
                "status": "expirada",
                "cliente": dados["cliente"],
                "nuit": dados.get("nuit"),
                "validade": validade.isoformat(),
            }

        return {
            "status": "ativa",
            "cliente": dados["cliente"],
            "nuit": dados.get("nuit"),
            "validade": validade.isoformat(),
        }

    except Exception:
        return {"status": "invalida", "cliente": "Erro na Licença", "validade": None}