from pathlib import Path
import sys
import unittest

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core import build_state, get_municipality
from app.server import TechGuardHandler
from app.spectral import _calculate_index


class TestTechGuardMunicipal(unittest.TestCase):
    def test_builds_three_municipal_scenarios(self):
        state = build_state()
        slugs = {item["slug"] for item in state["municipalities"]}
        self.assertEqual(slugs, {"blumenau", "joinville", "florianopolis"})
        self.assertEqual(state["summary"]["municipalities_total"], 3)

    def test_each_city_has_alert_and_official_sources(self):
        state = build_state()
        for city in state["municipalities"]:
            source_ids = {item["source_id"] for item in city["evidence"]}
            self.assertIn("sensores", source_ids)
            self.assertIn("cemaden", source_ids)
            self.assertIn("ana", source_ids)
            self.assertIn("ibge", source_ids)
            self.assertIn("sgb", source_ids)
            self.assertIn("mapbiomas", source_ids)
            self.assertTrue(city["alert"]["mobile_message"])
            self.assertIn(city["name"], city["alert"]["mobile_message"])

    def test_hand_layer_is_not_exposed(self):
        blumenau = get_municipality("blumenau")
        self.assertIsNotNone(blumenau)
        source_ids = {item["source_id"] for item in blumenau["evidence"]}
        self.assertNotIn("hand", source_ids)
        self.assertNotIn("hand", blumenau["official_cache"])
        self.assertEqual(blumenau["risk_level"], "critical")

    def test_pipeline_lists_only_available_sources(self):
        state = build_state()
        joinville = next(item for item in state["municipalities"] if item["slug"] == "joinville")
        blumenau = next(item for item in state["municipalities"] if item["slug"] == "blumenau")

        joinville_enrichment = joinville["pipeline_steps"][2]["description"]
        blumenau_enrichment = blumenau["pipeline_steps"][2]["description"]

        self.assertIn("7 fontes combinadas", joinville_enrichment)
        self.assertNotIn("HAND próprio", joinville_enrichment)
        self.assertIn("7 fontes combinadas", blumenau_enrichment)
        self.assertNotIn("HAND próprio", blumenau_enrichment)

    def test_evidence_marks_data_origin(self):
        state = build_state()
        for city in state["municipalities"]:
            for evidence in city["evidence"]:
                self.assertTrue(evidence["origin_label"])
                self.assertTrue(evidence["origin_detail"])
        self.assertFalse(state["data_status"]["is_realtime"])

    def test_spectral_index_modes_are_described(self):
        state = build_state()
        indices = {item["id"]: item for item in state["evidence"]["spectral_indices"]}

        self.assertEqual(set(indices), {"rgb", "ndvi", "ndwi", "mndwi", "ndbi"})
        self.assertTrue(indices["ndvi"]["is_true_index"])
        self.assertTrue(indices["mndwi"]["is_true_index"])
        self.assertIn("NIR", indices["ndvi"]["required_bands"])
        self.assertIn("SWIR", indices["mndwi"]["required_bands"])

    def test_spectral_index_formulas(self):
        arrays = {
            "red": np.array([[0.2]], dtype="float32"),
            "green": np.array([[0.4]], dtype="float32"),
            "nir": np.array([[0.6]], dtype="float32"),
            "swir16": np.array([[0.3]], dtype="float32"),
        }

        self.assertAlmostEqual(float(_calculate_index("ndvi", arrays)[0, 0]), 0.5, places=5)
        self.assertAlmostEqual(float(_calculate_index("mndwi", arrays)[0, 0]), 0.142857, places=5)
        self.assertAlmostEqual(float(_calculate_index("ndbi", arrays)[0, 0]), -0.333333, places=5)

    def test_telegram_message_uses_pipeline_alert(self):
        city = get_municipality("blumenau")
        message = TechGuardHandler._telegram_alert_message(city, "pt")

        self.assertIn("TechGuard Climate AI", message)
        self.assertIn(city["alert"]["identifier"], message)
        self.assertIn(city["alert"]["mobile_message"], message)
        self.assertIn("Horizonte", message)
        self.assertIn("pipeline demonstrativo", message)


if __name__ == "__main__":
    unittest.main()
