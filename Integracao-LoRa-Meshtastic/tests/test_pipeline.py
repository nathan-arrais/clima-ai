from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from techguard_alertas.dashboard import gerar_dashboard
from techguard_alertas.pipeline import criar_resumo, exportar_resultados, processar_payload, processar_payloads
from techguard_alertas.simulador import gerar_leituras


class TestPipeline(unittest.TestCase):
    def test_processa_payload_sem_risco_previo(self):
        payload = gerar_leituras(quantidade=1, seed=2)[0]
        payload.pop("risk_level")
        payload.pop("alert_message")
        processado = processar_payload(payload)
        self.assertIn(processado["risk_level"], {"safe", "attention", "alert", "critical"})
        self.assertTrue(processado["alert_message"])

    def test_exporta_resultados_e_dashboard(self):
        payloads = gerar_leituras(quantidade=4, seed=3)
        processados, erros = processar_payloads(payloads)
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp)
            arquivos = exportar_resultados(processados, erros, saida)
            resumo = criar_resumo(processados, erros)
            dashboard = gerar_dashboard(processados, resumo, saida / "dashboard.html")

            self.assertTrue(arquivos["jsonl"].exists())
            self.assertTrue(arquivos["csv"].exists())
            self.assertTrue(arquivos["resumo"].exists())
            self.assertTrue(arquivos["log"].exists())
            self.assertTrue(dashboard.exists())
            self.assertIn("Americas TechGuard", dashboard.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

