import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["ESCUDO_FIRESTORE"] = "0"

from main import ip_origem  # noqa: E402


def requisicao(xff: str | None, host: str = "10.0.0.1"):
    return SimpleNamespace(headers={"x-forwarded-for": xff} if xff else {}, client=SimpleNamespace(host=host))


def test_pelo_site_pega_o_cliente_antes_do_proxy_do_google():
    assert ip_origem(requisicao("187.49.12.201, 66.102.8.109")) == "187.49.12.201"


def test_direto_no_cloud_run_ignora_ip_forjado():
    # o cliente escreveu 9.9.9.9; o Cloud Run acrescentou o IP real no fim
    assert ip_origem(requisicao("9.9.9.9, 187.49.12.201")) == "187.49.12.201"


def test_forjar_ip_do_google_nao_adianta():
    assert ip_origem(requisicao("66.102.8.1, 187.49.12.201, 192.178.11.35")) == "187.49.12.201"


def test_sem_cabecalho_usa_a_conexao():
    assert ip_origem(requisicao(None)) == "10.0.0.1"
