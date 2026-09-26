"""API contract tests; these are inference checks and never fit a model."""

from pathlib import Path
import sys
import unittest

from fastapi.testclient import TestClient

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT))

from app.config import EXPECTED_MODEL_SHA256, INPUT_SCHEMA_PATH, MODEL_ARTIFACT_PATH, MODEL_METADATA_PATH
from app.main import app
from app.model_service import FertilizerModelService, ModelIntegrityError


VALID_PAYLOAD = {
    "District_Name": "Satara",
    "Soil_color": "Dark Brown",
    "Crop": "Wheat",
    "Nitrogen": 100.0,
    "Phosphorus": 45.0,
    "Potassium": 45.0,
    "pH": 6.5,
    "Rainfall": 500.0,
    "Temperature": 15.0,
}
KNOWN_CLASSES = {
    "10:10:10 NPK", "10:26:26 NPK", "12:32:16 NPK", "13:32:26 NPK", "18:46:00 NPK",
    "19:19:19 NPK", "20:20:20 NPK", "50:26:26 NPK", "Ammonium Sulphate", "Chilated Micronutrient",
    "DAP", "Ferrous Sulphate", "Hydrated Lime", "MOP", "Magnesium Sulphate", "SSP", "Sulphur", "Urea", "White Potash",
}


class FertilizerApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy", "model_loaded": True})

    def test_valid_prediction_is_known_with_bounded_confidence(self):
        response = self.client.post("/predict", json=VALID_PAYLOAD)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn(body["predicted_fertilizer"], KNOWN_CLASSES)
        self.assertGreaterEqual(body["confidence"], 0.0)
        self.assertLessEqual(body["confidence"], 1.0)

    def test_missing_required_field_is_rejected(self):
        payload = {key: value for key, value in VALID_PAYLOAD.items() if key != "Crop"}
        self.assertEqual(self.client.post("/predict", json=payload).status_code, 422)

    def test_extra_link_and_target_fields_are_rejected(self):
        for forbidden in ("unexpected", "Link", "Fertilizer"):
            payload = {**VALID_PAYLOAD, forbidden: "not accepted"}
            self.assertEqual(self.client.post("/predict", json=payload).status_code, 422)

    def test_non_finite_number_is_rejected(self):
        payload = {**VALID_PAYLOAD, "Nitrogen": "NaN"}
        self.assertEqual(self.client.post("/predict", json=payload).status_code, 422)

    def test_model_info(self):
        response = self.client.get("/model-info")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["model_type"], "ExtraTreesClassifier")
        self.assertEqual(response.json()["number_of_classes"], 19)
        self.assertEqual(response.json()["expected_input_feature_count"], 9)

    def test_checksum_verification_is_enforced(self):
        with self.assertRaises(ModelIntegrityError):
            service = FertilizerModelService(MODEL_ARTIFACT_PATH, MODEL_METADATA_PATH, INPUT_SCHEMA_PATH)
            original_checksum = EXPECTED_MODEL_SHA256
            import app.model_service as service_module
            service_module.EXPECTED_MODEL_SHA256 = "0" * 64
            try:
                service.load()
            finally:
                service_module.EXPECTED_MODEL_SHA256 = original_checksum


if __name__ == "__main__":
    unittest.main()
