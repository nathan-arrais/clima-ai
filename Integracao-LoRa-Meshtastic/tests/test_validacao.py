from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from techguard_alertas.simulador import gerar_leituras
from techguard_alertas.validacao import validar_payload


class TestValidacao(unittest.TestCase):
    def test_payload_simulado_e_valido(self):
        payload = gerar_leituras(quantidade=1, seed=1)[0]
        self.assertEqual(validar_payload(payload, completo=True), [])

    def test_payload_invalido_retorna_erros(self):
        payload = {
            "device_id": "",
            "timestamp": "18/07/2026 22:00",
            "latitude": -120,
            "longitude": -48.8,
            "sensor_type": "nivel_agua",
            "sensor_value": "alto",
            "unit": "cm",
            "source": "simulação",
        }
        erros = validar_payload(payload, completo=True)
        self.assertGreaterEqual(len(erros), 4)
        self.assertTrue(any("node_name" in erro for erro in erros))
        self.assertTrue(any("sensor_value" in erro for erro in erros))


if __name__ == "__main__":
    unittest.main()

