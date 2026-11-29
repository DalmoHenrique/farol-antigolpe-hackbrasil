import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import agora_brasilia  # noqa: E402


def test_horario_no_fuso_de_brasilia():
    # O Cloud Run roda em UTC; o horário mostrado na tela tem que ser o de Brasília
    assert agora_brasilia().utcoffset() == timedelta(hours=-3)
