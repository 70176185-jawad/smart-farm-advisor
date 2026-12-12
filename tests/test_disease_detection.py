"""Unit tests for Module 1: Wheat Leaf Disease Detection."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

try:
    import torch
    import torchvision  # noqa: F401

    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

if HAS_TORCH:
    from modules.disease_detection import (
        SYNTHETIC_CLASSES,
        clear_model_cache,
        compute_classification_metrics,
        generate_synthetic_disease_dataset,
        predict_disease,
        save_confusion_matrix_image,
    )
    from modules.disease_detection.dataset_prep import (
        build_leak_free_subset_splits,
        normalize_split_folder_class,
        save_split_manifest,
    )
    from modules.disease_detection.train import (
        stratified_train_val_test_split,
        train_disease_model,
    )


@unittest.skipUnless(HAS_TORCH, "PyTorch and torchvision are required for Module 1 tests.")
class TestDiseaseDetectionModule(unittest.TestCase):
    def setUp(self) -> None:
        clear_model_cache()

    def tearDown(self) -> None:
        clear_model_cache()

    def test_synthetic_generator_creates_classes_and_notice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "synthetic_leaf"
            generate_synthetic_disease_dataset(
                output_dir=out_dir,
                images_per_class=4,
                image_size=96,
                seed=7,
            )
            self.assertTrue((out_dir / "SYNTHETIC_DATA_NOTICE.txt").is_file())
            for cls in SYNTHETIC_CLASSES:
                imgs = list((out_dir / cls).glob("*.png"))
                self.assertEqual(len(imgs), 4)

    def test_stratified_split_disjoint_and_covers_all_classes(self) -> None:
        targets = [0] * 10 + [1] * 10 + [2] * 10 + [3] * 10
        train_idx, val_idx, test_idx = stratified_train_val_test_split(
            targets, train_ratio=0.70, val_ratio=0.15, seed=42
        )
        self.assertEqual(len(train_idx) + len(val_idx) + len(test_idx), len(targets))
        self.assertTrue(set(train_idx).isdisjoint(val_idx))
        self.assertTrue(set(train_idx).isdisjoint(test_idx))
        self.assertTrue(set(val_idx).isdisjoint(test_idx))
        for split in (train_idx, val_idx, test_idx):
            split_labels = {targets[i] for i in split}
            self.assertEqual(split_labels, {0, 1, 2, 3})

    def test_compute_metrics_and_confusion_matrix_png(self) -> None:
        class_names = ["Healthy", "Yellow_Rust"]
        y_true = [0, 0, 1, 1]
        y_pred = [0, 1, 1, 1]
        metrics = compute_classification_metrics(y_true, y_pred, class_names)

        self.assertAlmostEqual(metrics["accuracy"], 0.75)
        self.assertAlmostEqual(metrics["per_class"]["Healthy"]["precision"], 1.0)
        self.assertAlmostEqual(metrics["per_class"]["Healthy"]["recall"], 0.5)
        self.assertAlmostEqual(metrics["per_class"]["Yellow_Rust"]["recall"], 1.0)
        self.assertEqual(metrics["confusion_matrix"], [[1, 1], [0, 2]])

        with tempfile.TemporaryDirectory() as tmp:
            png_path = Path(tmp) / "cm.png"
            save_confusion_matrix_image(
                metrics["confusion_matrix"], class_names, png_path, is_synthetic=True
            )
            self.assertTrue(png_path.is_file())
            self.assertGreater(png_path.stat().st_size, 0)

    def test_end_to_end_train_and_predict_with_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / "raw_empty"
            sample_dir = root / "sample_syn"
            model_path = root / "models" / "disease_cnn.pt"
            classes_path = root / "models" / "disease_classes.json"
            metadata_path = root / "models" / "disease_metadata.json"
            manifest_path = root / "models" / "disease_split_manifest.json"
            cm_path = root / "models" / "cm.png"

            summary = train_disease_model(
                raw_dir=raw_dir,
                sample_dir=sample_dir,
                model_path=model_path,
                classes_path=classes_path,
                metadata_path=metadata_path,
                manifest_path=manifest_path,
                confusion_matrix_path=cm_path,
                image_size=96,
                epochs=1,
                batch_size=8,
                pretrained=False,
                freeze_backbone=True,
                synthetic_images_per_class=6,
                seed=42,
            )
            self.assertTrue(summary["is_synthetic"])
            self.assertTrue(model_path.is_file())
            self.assertTrue(classes_path.is_file())
            self.assertTrue(metadata_path.is_file())
            self.assertTrue(manifest_path.is_file())
            self.assertTrue(cm_path.is_file())
            self.assertIn("accuracy", summary["evaluation"])
            self.assertIn("per_class", summary["evaluation"])

            sample_img = next((sample_dir / "Yellow_Rust").glob("*.png"))
            # Normal threshold (0.0 guarantees confident branch for structure check)
            confident_res = predict_disease(
                sample_img, lang="ur", confidence_threshold=0.0, model_path=model_path
            )
            self.assertFalse(confident_res["is_uncertain"])
            self.assertTrue(confident_res["is_synthetic_model"])
            self.assertIsNotNone(confident_res["synthetic_warning"])
            self.assertIn("en", confident_res["treatment_bilingual"])
            self.assertIn("ur", confident_res["treatment_bilingual"])

            # High threshold (1.01 guarantees low-confidence fallback branch)
            with Image.open(sample_img) as img:
                uncertain_res = predict_disease(
                    img, lang="en", confidence_threshold=1.01, model_path=model_path
                )
            self.assertTrue(uncertain_res["is_uncertain"])
            self.assertEqual(uncertain_res["predicted_class"], "Uncertain")
            self.assertIn("not sure", uncertain_res["fallback_message"].lower())
            self.assertIn("consult an expert", uncertain_res["fallback_message"].lower())

    def test_leak_free_dedup_groups_rotations_and_excludes_conflicts(self) -> None:
        self.assertEqual(normalize_split_folder_class("valid", "blast_test_valid"), "Blast")
        self.assertEqual(normalize_split_folder_class("test", "stem_fly_test"), "Stem fly")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "presplit"
            for split_dir, folder_a, folder_b in (
                ("train", "Healthy", "Aphid"),
                ("valid", "healthy_valid", "aphid_valid"),
                ("test", "healthy_test", "aphid_test"),
            ):
                (root / split_dir / folder_a).mkdir(parents=True)
                (root / split_dir / folder_b).mkdir(parents=True)

            # Create 4 distinct patterned images for Healthy and 4 for Aphid
            def make_pattern(seed_offset: int) -> Image.Image:
                img = Image.new("RGB", (64, 64), (30 + seed_offset * 20, 120, 40))
                for p in range(0, 64, 4):
                    img.putpixel((p, (p + seed_offset * 7) % 64), (240, 220, 30))
                    img.putpixel(((p * 3 + seed_offset) % 64, p), (20, 40, 220))
                return img

            for i in range(4):
                make_pattern(i).save(root / "train" / "Healthy" / f"h_{i}.png")
                make_pattern(i + 10).save(root / "train" / "Aphid" / f"a_{i}.png")

            # Add flipped/rotated duplicate of h_0 inside valid/healthy_valid (same class -> grouped!)
            make_pattern(0).transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(
                root / "valid" / "healthy_valid" / "h_0_flip.png"
            )
            # Add byte-identical conflict image under BOTH Healthy and Aphid -> must be excluded!
            conflict_img = make_pattern(99)
            conflict_img.save(root / "test" / "healthy_test" / "conflict.png")
            conflict_img.save(root / "train" / "Aphid" / "conflict.png")

            manifest = build_leak_free_subset_splits(
                root, max_train_per_class=10, hamming_threshold=4, seed=42, rel_anchor=root
            )
            self.assertEqual(manifest["conflict_group_count"], 1)
            self.assertEqual(manifest["conflict_image_count"], 2)

            all_used = [
                entry["rel_path"]
                for split_items in manifest["splits"].values()
                for entry in split_items
            ]
            # Conflicting image paths must never appear in any split
            self.assertFalse(any("conflict.png" in p for p in all_used))
            # h_0 and its horizontal flip must never be in different splits
            h0_splits = {
                sp
                for sp, items in manifest["splits"].items()
                for it in items
                if "h_0" in it["rel_path"]
            }
            self.assertLessEqual(len(h0_splits), 1)

            manifest_out = Path(tmp) / "manifest.json"
            save_split_manifest(manifest, manifest_out)
            self.assertTrue(manifest_out.is_file())


if __name__ == "__main__":
    unittest.main()
