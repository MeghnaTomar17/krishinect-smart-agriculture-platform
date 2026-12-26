import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from plantvillage_audit import find_duplicate_groups, parse_class_label, scan_dataset


class PlantVillageAuditTests(unittest.TestCase):
    def test_parse_original_labels_without_rewriting(self):
        self.assertEqual(
            parse_class_label("Pepper,_bell___Bacterial_spot"),
            ("Pepper,_bell", "Bacterial_spot", "diseased"),
        )
        self.assertEqual(
            parse_class_label("Tomato___healthy"),
            ("Tomato", "healthy", "healthy"),
        )
        self.assertEqual(parse_class_label("unrecognized"), (None, None, "unknown"))

    def test_scan_records_readability_and_unexpected_entries(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            healthy = root / "Apple___healthy"
            healthy.mkdir()
            diseased = root / "Apple___Apple_scab"
            diseased.mkdir()
            image_path = healthy / "same.jpg"
            Image.new("RGB", (12, 8), (25, 90, 140)).save(image_path, format="JPEG")
            shutil.copyfile(image_path, diseased / "copy.jpg")
            (healthy / "broken.jpg").write_bytes(b"not an image")
            (healthy / "notes.txt").write_text("unexpected", encoding="utf-8")
            (root / "root-note.txt").write_text("unexpected", encoding="utf-8")
            strange = root / "unknown-label"
            strange.mkdir()
            Image.new("L", (5, 5), 127).save(strange / "gray.png")

            records, unexpected = scan_dataset(root, "synthetic-fixture")

        self.assertEqual(len(records), 4)
        self.assertEqual(sum(row["readability_status"] == "readable" for row in records), 3)
        self.assertEqual(sum(row["readability_status"] == "unreadable" for row in records), 1)
        broken = next(row for row in records if row["relative_image_path"].endswith("broken.jpg"))
        self.assertIsNotNone(broken["sha256"])
        self.assertIsNotNone(broken["readability_error"])
        gray = next(row for row in records if row["relative_image_path"].endswith("gray.png"))
        self.assertEqual(gray["channel_count"], 1)
        self.assertEqual(gray["health_status"], "unknown")
        self.assertTrue(any(row["entry_type"] == "non_image_file" for row in unexpected))
        self.assertTrue(any(row["entry_type"] == "file_at_dataset_root" for row in unexpected))
        self.assertTrue(any(row["entry_type"] == "unrecognized_class_directory" for row in unexpected))

    def test_exact_and_perceptual_cross_class_duplicates(self):
        records = [
            {"sha256": "same-bytes", "phash_64": "0000000000000000", "relative_image_path": "a.jpg", "original_class_label": "Apple___healthy"},
            {"sha256": "same-bytes", "phash_64": "0000000000000000", "relative_image_path": "b.jpg", "original_class_label": "Apple___Apple_scab"},
            {"sha256": "different", "phash_64": "0000000000000001", "relative_image_path": "c.jpg", "original_class_label": "Tomato___healthy"},
            {"sha256": "other", "phash_64": "ffffffffffffffff", "relative_image_path": "d.jpg", "original_class_label": "Potato___healthy"},
        ]
        exact, identical, near = find_duplicate_groups(records, phash_radius=1)
        self.assertEqual(len(exact), 1)
        self.assertTrue(exact[0]["cross_class_conflict"])
        self.assertEqual(len(identical), 1)
        self.assertTrue(identical[0]["cross_class_candidate"])
        self.assertEqual(len(near), 1)
        self.assertEqual(near[0]["hamming_distance"], 1)
        self.assertTrue(near[0]["cross_class_candidate"])


if __name__ == "__main__":
    unittest.main()
