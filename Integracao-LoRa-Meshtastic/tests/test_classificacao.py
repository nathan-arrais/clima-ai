from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from techguard_alertas.classificacao import classificar_risco, gerar_mensagem_alerta


class TestClassificacao(unittest.TestCase):
    def test_classifica_nivel_agua_em_quatro_faixas(self):
        self.assertEqual(classificar_risco("nivel_agua", 42), "safe")
        self.assertEqual(classificar_risco("nivel_agua", 60), "attention")
        self.assertEqual(classificar_risco("nivel_agua", 100), "alert")
        self.assertEqual(classificar_risco("nivel_agua", 150), "critical")

    def test_classifica_chuva_acumulada(self):
        self.assertEqual(classificar_risco("chuva_acumulada", 9.9), "safe")
        self.assertEqual(classificar_risco("chuva_acumulada", 10), "attention")
        self.assertEqual(classificar_risco("chuva_acumulada", 30), "alert")
        self.assertEqual(classificar_risco("chuva_acumulada", 50), "critical")

    def test_gera_mensagem_curta_em_portugues(self):
        payload = {
            "device_id": "tg-01",
            "node_name": "Ponto de Teste",
            "sensor_type": "nivel_agua",
            "sensor_value": 151,
            "unit": "cm",
        }
        mensagem = gerar_mensagem_alerta(payload, "critical")
        self.assertIn("Crítico", mensagem)
        self.assertIn("Ponto de Teste", mensagem)


if __name__ == "__main__":
    unittest.main()

