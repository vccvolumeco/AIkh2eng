import unittest

from fastapi.testclient import TestClient

from app.main import app


class LocalApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://127.0.0.1")

    def test_home_serves_translator(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("AIបកប្រែរ", response.text)

    def test_status_reports_model_installation(self):
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.json()),
            {"translation_model", "speech_model"},
        )

    def test_rejects_cross_origin_api_requests(self):
        response = self.client.get(
            "/api/status",
            headers={"origin": "http://example.com"},
        )
        self.assertEqual(response.status_code, 403)

    def test_rejects_invalid_translation_direction(self):
        response = self.client.post(
            "/api/translate",
            json={"text": "hello", "source": "en", "target": "en"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("different", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
