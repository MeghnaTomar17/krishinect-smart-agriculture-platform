import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from training_readiness import (
    eligibility_manifest,
    exact_duplicate_manifest,
    expand_hash_pairs,
    filename_leaf_group_manifest,
    same_hash_groups,
)


class TrainingReadinessTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {
                "relative_image_path": "Apple___healthy/b.jpg",
                "original_class_label": "Apple___healthy",
                "crop_name": "Apple",
                "disease_name": "healthy",
                "image_mode": "RGB",
                "file_size_bytes": 100,
                "sha256": "same",
                "phash_64": "0000000000000000",
            },
            {
                "relative_image_path": "Apple___healthy/a.jpg",
                "original_class_label": "Apple___healthy",
                "crop_name": "Apple",
                "disease_name": "healthy",
                "image_mode": "RGB",
                "file_size_bytes": 100,
                "sha256": "same",
                "phash_64": "0000000000000000",
            },
            {
                "relative_image_path": "Tomato___healthy/c.jpg",
                "original_class_label": "Tomato___healthy",
                "crop_name": "Tomato",
                "disease_name": "healthy",
                "image_mode": "RGBA",
                "file_size_bytes": 120,
                "sha256": "other",
                "phash_64": "0000000000000001",
            },
            {
                "relative_image_path": "Potato___healthy/d.jpg",
                "original_class_label": "Potato___healthy",
                "crop_name": "Potato",
                "disease_name": "healthy",
                "image_mode": "RGB",
                "file_size_bytes": 90,
                "sha256": "third",
                "phash_64": "ffffffffffffffff",
            },
        ]

    def test_exact_duplicate_representative_is_deterministic(self):
        groups = exact_duplicate_manifest(self.records)
        self.assertEqual(len(groups), 2)
        reps = [row for row in groups if row["is_representative"]]
        self.assertEqual([row["relative_image_path"] for row in reps], ["Apple___healthy/a.jpg"])
        redundant = [row for row in groups if not row["is_representative"]]
        self.assertEqual([row["exact_duplicate_disposition"] for row in redundant], ["redundant_exact_duplicate"])

    def test_hash_bucket_pair_expands_to_unique_image_pairs(self):
        hash_pairs = [{"left_phash": "0000000000000000", "right_phash": "0000000000000001", "hamming_distance": 1}]
        pairs = expand_hash_pairs(self.records, hash_pairs)
        self.assertEqual(len(pairs), 2)
        self.assertEqual({row["pair_class_relation"] for row in pairs}, {"cross_class"})
        self.assertEqual(len({row["candidate_id"] for row in pairs}), 2)

    def test_eligibility_preserves_labels_and_precedence(self):
        exact = exact_duplicate_manifest(self.records)
        hash_pairs = [{"left_phash": "0000000000000000", "right_phash": "0000000000000001", "hamming_distance": 1}]
        candidates = expand_hash_pairs(self.records, hash_pairs)
        groups = same_hash_groups(self.records)
        result = eligibility_manifest(self.records, exact, candidates, groups)
        by_path = {row["relative_image_path"]: row for row in result}
        self.assertEqual(by_path["Apple___healthy/a.jpg"]["training_eligibility_status"], "unresolved_review")
        self.assertEqual(by_path["Apple___healthy/b.jpg"]["training_eligibility_status"], "redundant_exact_duplicate")
        self.assertEqual(by_path["Tomato___healthy/c.jpg"]["training_eligibility_status"], "unresolved_review")
        self.assertEqual(by_path["Potato___healthy/d.jpg"]["training_eligibility_status"], "eligible")
        self.assertEqual(by_path["Tomato___healthy/c.jpg"]["original_class_label"], "Tomato___healthy")
        self.assertIn("Convert alpha-bearing image", by_path["Tomato___healthy/c.jpg"]["required_preprocessing_action"])

    def test_explicit_leaf_day_filename_tokens_make_provisional_group(self):
        records = [
            {
                "relative_image_path": "Tomato___Late_blight/a___GHLB Leaf 5 Day 1.JPG",
                "original_class_label": "Tomato___Late_blight",
                "sha256": "a",
            },
            {
                "relative_image_path": "Tomato___Late_blight/b___GHLB Leaf 5 Day 7.JPG",
                "original_class_label": "Tomato___Late_blight",
                "sha256": "b",
            },
        ]
        groups = filename_leaf_group_manifest(records)
        self.assertEqual(len(groups), 2)
        self.assertEqual({row["filename_leaf_group_id"] for row in groups}, {"LEAF-TOKEN-0001"})
        self.assertTrue(all(row["group_has_multiple_days"] for row in groups))
        self.assertTrue(all(row["human_review_status"] == "source_confirmation_and_visual_review_pending" for row in groups))


if __name__ == "__main__":
    unittest.main()
