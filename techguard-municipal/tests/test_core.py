import json
from pathlib import Path
import sys
import unittest

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core import build_evidence_index, build_state, get_municipality
from app.nowcasting import (
    NowcastUnavailable,
    build_rainfall_forcing,
    build_static_stack,
    model_status,
    render_nowcast_png,
    run_nowcast,
)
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


class TestNowcastingModel(unittest.TestCase):
    """O nowcasting precisa ser saída de modelo, não número escrito à mão."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.status = model_status()
        if not cls.status["available"]:
            raise unittest.SkipTest(f"Modelo indisponível: {cls.status['reason']}")
        cls.state = build_state()

    def test_checkpoint_reports_expected_architecture(self):
        self.assertEqual(self.status["model_name"], "Mini U-RNN")
        self.assertEqual(self.status["parameters"], 4801)
        self.assertIn("ConvGRU", self.status["architecture"])
        for scale in ("flood_scale_m", "rain_scale_mm_per_step", "cumulative_rain_scale_mm"):
            self.assertGreater(self.status["scales"][scale], 0)

    def test_every_municipality_gets_live_model_output(self):
        for city in self.state["municipalities"]:
            nowcast = city["nowcasting"]
            self.assertTrue(nowcast["is_live_model"], f"{city['slug']} não usou o modelo")
            self.assertTrue(np.isfinite(nowcast["max_depth_m"]))
            self.assertGreaterEqual(nowcast["max_depth_m"], 0.0)
            self.assertEqual(nowcast["model"]["parameters"], 4801)
            self.assertGreater(nowcast["model"]["rollout_steps"], 0)

    def test_depths_differ_between_municipalities(self):
        depths = {city["slug"]: city["nowcasting"]["max_depth_m"] for city in self.state["municipalities"]}
        self.assertEqual(
            len(set(depths.values())),
            len(depths),
            f"O forçamento por município não chegou ao modelo: {depths}",
        )

    def test_deeper_forecast_where_rainfall_is_heavier(self):
        depths = {city["slug"]: city["nowcasting"]["max_depth_m"] for city in self.state["municipalities"]}
        rain = {
            city["slug"]: city["nowcasting"]["forcing"]["total_rain_mm"]
            for city in self.state["municipalities"]
        }
        by_rain = sorted(rain, key=lambda slug: rain[slug])
        by_depth = sorted(depths, key=lambda slug: depths[slug])
        self.assertEqual(by_rain, by_depth, f"Profundidade não acompanha a chuva: {rain} / {depths}")

    def test_nowcasting_evidence_is_marked_as_live_model(self):
        for city in self.state["municipalities"]:
            evidence = next(item for item in city["evidence"] if item["source_id"] == "nowcasting")
            self.assertEqual(evidence["origin_type"], "live_model")
            self.assertEqual(evidence["origin_label"], "Modelo executado no servidor")
            self.assertIn("U-RNN", evidence["source_name"])

    def test_inference_is_deterministic(self):
        blumenau = get_municipality("blumenau")
        first = run_nowcast(blumenau)
        second = run_nowcast(blumenau)
        self.assertEqual(first["max_depth_m"], second["max_depth_m"])
        self.assertEqual(first["flooded_area_percent"], second["flooded_area_percent"])

    def test_blumenau_uses_its_own_rasters_and_others_use_proxy(self):
        blumenau = get_municipality("blumenau")
        _, provenance = build_static_stack(blumenau)
        self.assertTrue(provenance["uses_local_rasters"])
        self.assertIn("dem_blumenau", provenance["dem"])

        joinville = get_municipality("joinville")
        _, proxy = build_static_stack(joinville)
        self.assertFalse(proxy["uses_local_rasters"])
        self.assertIn("location1", proxy["dem"])

    def test_static_maps_follow_mapbiomas_urban_fraction(self):
        for slug in ("blumenau", "joinville", "florianopolis"):
            city = get_municipality(slug)
            stack, provenance = build_static_stack(city)
            self.assertEqual(stack.shape, (3, 128, 128))
            self.assertTrue(np.isfinite(stack).all())
            urban_fraction = provenance["urban_area_percent"] / 100.0
            self.assertAlmostEqual(provenance["impervious_mean"], urban_fraction, delta=0.05)

    def test_rainfall_forcing_covers_spinup_and_horizon(self):
        city = get_municipality("blumenau")
        series, meta = build_rainfall_forcing(city)
        expected = meta["spinup_steps"] + meta["forecast_steps"]
        self.assertEqual(series.shape[0], expected)
        self.assertTrue((series >= 0).all())
        # A intensidade atual é a maior entre CEMADEN e sensor, agregação conservadora.
        self.assertEqual(meta["current_intensity_mm_per_hour"], 65.1)
        self.assertAlmostEqual(meta["total_rain_mm"], float(series.sum()), places=0)

    def test_confidence_is_declared_as_heuristic(self):
        city = get_municipality("blumenau")
        confidence = run_nowcast(city)["confidence"]
        self.assertFalse(confidence["is_calibrated_probability"])
        self.assertGreaterEqual(confidence["percent"], 0.0)
        self.assertLessEqual(confidence["percent"], 100.0)
        self.assertEqual(
            set(confidence["components"]),
            {"model_skill_r2", "static_map_domain", "forcing_within_training_range", "rollout_stability"},
        )

    def test_depth_map_renders_as_png(self):
        city = get_municipality("blumenau")
        data, result = render_nowcast_png(city, width=256, height=256)
        self.assertTrue(data.startswith(b"\x89PNG"))
        self.assertGreater(len(data), 500)
        self.assertEqual(result["model"]["name"], "Mini U-RNN")

    def test_evidence_index_exposes_model_audit_material(self):
        index = build_evidence_index()["nowcasting_model"]
        self.assertTrue(index["available"])
        self.assertEqual(index["risk_thresholds_m"], {"attention": 0.05, "alert": 0.12, "critical": 0.25})
        self.assertTrue(index["limitations"])
        self.assertIn("metrics_autoregressive", index)

    def test_state_never_serializes_the_raw_grid(self):
        for city in self.state["municipalities"]:
            self.assertNotIn("depth_grid", city["nowcasting"])
        json.dumps(self.state, ensure_ascii=False)


class TestNowcastingFallback(unittest.TestCase):
    """Sem checkpoint, o painel precisa declarar contingência em vez de fingir modelo."""

    def test_missing_checkpoint_falls_back_and_declares_itself(self):
        from app import nowcasting

        original = nowcasting.URNN_CHECKPOINT
        moved = original.with_suffix(".pt.disabled")
        if not original.exists():
            self.skipTest("Checkpoint ausente; nada a desabilitar.")

        original.rename(moved)
        nowcasting._MODEL_CACHE.clear()
        nowcasting._RESULT_CACHE.clear()
        try:
            with self.assertRaises(NowcastUnavailable):
                nowcasting.load_model()

            city = get_municipality("blumenau")
            nowcast = city["nowcasting"]
            self.assertFalse(nowcast["is_live_model"])
            self.assertIn("Checkpoint ausente", nowcast["unavailable_reason"])
            # O valor de contingência vem do JSON, e não é apresentado como saída de modelo.
            self.assertEqual(nowcast["max_depth_m"], 0.32)
            self.assertNotIn("model", nowcast)

            evidence = next(item for item in city["evidence"] if item["source_id"] == "nowcasting")
            self.assertEqual(evidence["origin_label"], "Valor de contingência")
            self.assertNotEqual(evidence["origin_type"], "live_model")
        finally:
            moved.rename(original)
            nowcasting._MODEL_CACHE.clear()
            nowcasting._RESULT_CACHE.clear()


if __name__ == "__main__":
    unittest.main()
