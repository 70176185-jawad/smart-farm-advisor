"""Unit tests for the Smart Farm Advisor shared data layer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from shared import (
    DISEASE_CONFIDENCE_THRESHOLD,
    PUNJAB_DISTRICTS,
    get_disease_treatment,
    get_district,
    list_districts,
    load_crop_coefficients_kb,
    load_soil_rules_kb,
    load_treatments_kb,
    localize_value,
    normalize_disease_key,
    normalize_lang,
    resolve_disease_dataset_dir,
    resolve_yield_dataset_path,
    t,
)


class TestConfigAndLocalization(unittest.TestCase):
    def test_confidence_threshold_range(self) -> None:
        self.assertGreater(DISEASE_CONFIDENCE_THRESHOLD, 0.0)
        self.assertLess(DISEASE_CONFIDENCE_THRESHOLD, 1.0)

    def test_normalize_lang_defaults(self) -> None:
        self.assertEqual(normalize_lang("en"), "en")
        self.assertEqual(normalize_lang("UR"), "ur")
        self.assertEqual(normalize_lang("fr"), "en")
        self.assertEqual(normalize_lang(None), "en")

    def test_translation_en_and_ur(self) -> None:
        msg_en = t("low_confidence_fallback", "en", confidence=0.42, threshold=0.60)
        msg_ur = t("low_confidence_fallback", "ur", confidence=0.42, threshold=0.60)
        self.assertIn("consult an expert", msg_en.lower())
        self.assertIn("42%", msg_en)
        self.assertIn("مشورہ", msg_ur)
        self.assertIn("42%", msg_ur)

    def test_localize_value(self) -> None:
        val = {"en": "Wheat", "ur": "گندم"}
        self.assertEqual(localize_value(val, "en"), "Wheat")
        self.assertEqual(localize_value(val, "ur"), "گندم")
        self.assertEqual(localize_value("plain", "ur"), "plain")


class TestDistricts(unittest.TestCase):
    def test_punjab_districts_loaded(self) -> None:
        self.assertGreaterEqual(len(PUNJAB_DISTRICTS), 8)
        faisalabad = get_district("Faisalabad")
        self.assertAlmostEqual(faisalabad.latitude, 31.4504, places=2)
        self.assertEqual(faisalabad.display_name("ur"), "فیصل آباد")

    def test_unknown_district_raises(self) -> None:
        with self.assertRaises(ValueError):
            get_district("NonExistentCity")

    def test_list_districts_localized(self) -> None:
        ur_list = list_districts("ur")
        names = {d["id"]: d["name"] for d in ur_list}
        self.assertEqual(names["lahore"], "لاہور")
        self.assertEqual(names["rawalpindi"], "راولپنڈی")


class TestKnowledgeBases(unittest.TestCase):
    def test_treatments_kb_and_aliases(self) -> None:
        kb = load_treatments_kb()
        self.assertIn("Yellow_Rust", kb["diseases"])
        self.assertEqual(normalize_disease_key("stripe rust"), "Yellow_Rust")
        self.assertEqual(normalize_disease_key("leaf_rust"), "Brown_Rust")

        ur_card = get_disease_treatment("Yellow_Rust", lang="ur")
        self.assertTrue(ur_card["found"])
        self.assertIn("پیلا زنگ", ur_card["display_name"])
        self.assertGreater(len(ur_card["cultural_and_preventive"]), 0)

        missing = get_disease_treatment("Unknown_Blight", lang="en")
        self.assertFalse(missing["found"])

        # All 15 real dataset classes resolve cleanly; 8 new classes are marked needs_expert_review
        expected_classes = [
            "Aphid",
            "Black Rust",
            "Blast",
            "Brown Rust",
            "Common Root Rot",
            "Fusarium Head Blight",
            "Healthy",
            "Leaf Blight",
            "Mildew",
            "Mite",
            "Septoria",
            "Smut",
            "Stem fly",
            "Tan spot",
            "Yellow Rust",
        ]
        for cls_name in expected_classes:
            en_card = get_disease_treatment(cls_name, lang="en")
            ur_card = get_disease_treatment(cls_name, lang="ur")
            self.assertTrue(en_card["found"], f"Missing treatment for {cls_name}")
            self.assertTrue(ur_card["found"], f"Missing Urdu treatment for {cls_name}")
            self.assertTrue(en_card["disclaimer"])

        for new_cls in (
            "Aphid",
            "Blast",
            "Common Root Rot",
            "Fusarium Head Blight",
            "Leaf Blight",
            "Mite",
            "Stem fly",
            "Tan spot",
        ):
            card = get_disease_treatment(new_cls, lang="en")
            self.assertTrue(card["needs_expert_review"], f"{new_cls} must be marked needs_expert_review")
            self.assertNotIn("ml/ha", card["treatment_guidance"].lower())
            self.assertNotIn("g/acre", card["treatment_guidance"].lower())

    def test_crop_coefficients_kb(self) -> None:
        kb = load_crop_coefficients_kb()
        self.assertEqual(len(kb["growth_stages"]), 4)
        self.assertIn("loam", kb["soil_textures"])
        self.assertGreaterEqual(len(kb["critical_stages_punjab"]), 4)

    def test_soil_rules_kb(self) -> None:
        kb = load_soil_rules_kb()
        self.assertIn("irrigated", kb["nutrient_targets_kg_per_ha"])
        self.assertIn("rainfed", kb["nutrient_targets_kg_per_ha"])
        self.assertIn("DAP", kb["fertilizers"])
        self.assertIn("Urea", kb["fertilizers"])
        self.assertIn("SOP", kb["fertilizers"])


class TestDataResolver(unittest.TestCase):
    def test_disease_resolver_prefers_real_over_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_dir = root / "raw_images"
            sample_dir = root / "sample_images"
            (sample_dir / "Healthy").mkdir(parents=True)
            (sample_dir / "Yellow_Rust").mkdir(parents=True)
            (sample_dir / "Healthy" / "a.png").write_bytes(b"fake")
            (sample_dir / "Yellow_Rust" / "b.png").write_bytes(b"fake")

            # No real images yet -> selects synthetic
            res_syn = resolve_disease_dataset_dir(real_dir=real_dir, sample_dir=sample_dir)
            self.assertTrue(res_syn.is_synthetic)
            self.assertEqual(res_syn.source_type, "synthetic")
            self.assertTrue(res_syn.exists)
            self.assertEqual(res_syn.item_count, 2)

            # Add real images -> auto-switches to real
            (real_dir / "Healthy").mkdir(parents=True)
            (real_dir / "Yellow_Rust").mkdir(parents=True)
            (real_dir / "Healthy" / "r1.jpg").write_bytes(b"real")
            (real_dir / "Yellow_Rust" / "r2.jpg").write_bytes(b"real")

            res_real = resolve_disease_dataset_dir(real_dir=real_dir, sample_dir=sample_dir)
            self.assertFalse(res_real.is_synthetic)
            self.assertEqual(res_real.source_type, "real")
            self.assertEqual(res_real.item_count, 2)

            # Pre-split train/valid/test layout should count true classes (not 3 splits)
            presplit_dir = root / "presplit_real"
            for sp in ("train", "valid", "test"):
                (presplit_dir / sp / "Healthy").mkdir(parents=True)
                (presplit_dir / sp / "Aphid").mkdir(parents=True)
                (presplit_dir / sp / "Healthy" / "h.png").write_bytes(b"real")
                (presplit_dir / sp / "Aphid" / "a.png").write_bytes(b"real")
            res_pre = resolve_disease_dataset_dir(real_dir=presplit_dir, sample_dir=sample_dir)
            self.assertFalse(res_pre.is_synthetic)
            self.assertIn("2 classes", res_pre.description_en)
            self.assertEqual(res_pre.item_count, 6)

    def test_yield_resolver_prefers_real_csv_over_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / "raw_yield"
            raw_dir.mkdir()
            sample_csv = root / "sample.csv"
            sample_csv.write_text("district,yield_t_ha\nlahore,3.5\n", encoding="utf-8")

            res_syn = resolve_yield_dataset_path(
                raw_dir=raw_dir, sample_csv=sample_csv, explicit_real_csv=None
            )
            self.assertTrue(res_syn.is_synthetic)
            self.assertEqual(res_syn.item_count, 1)

            real_csv = raw_dir / "punjab_real.csv"
            real_csv.write_text(
                "district,yield_t_ha\nlahore,3.8\nmultan,4.1\n", encoding="utf-8"
            )
            res_real = resolve_yield_dataset_path(
                raw_dir=raw_dir, sample_csv=sample_csv, explicit_real_csv=None
            )
            self.assertFalse(res_real.is_synthetic)
            self.assertEqual(res_real.path, real_csv)
            self.assertEqual(res_real.item_count, 2)


if __name__ == "__main__":
    unittest.main()
