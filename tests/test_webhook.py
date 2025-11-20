import unittest
from fastapi.testclient import TestClient

from app.main import app
from app.broker.fake import FakeBrokerClient
from app.services import TradingService


class TestWebhookEndpoint(unittest.TestCase):
    def setUp(self):
        """
        Reset the broker client and trading service on the app module for each test.
        This avoids cross-test contamination when using module-level singletons.
        """
        import app.main  # import inside method to access module directly
        fake_client = FakeBrokerClient()
        app.main.broker_client = fake_client
        app.main.trading_service = TradingService(fake_client)

    def test_webhook_success(self):
        client = TestClient(app)
        resp = client.post(
            "/webhook/trade",
            json={"symbol": "EURUSD", "side": "buy", "volume": 0.1},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("broker_order_id", data)

    def test_webhook_invalid_symbol(self):
        client = TestClient(app)
        resp = client.post(
            "/webhook/trade",
            json={"symbol": "FOOBAR", "side": "sell", "volume": 0.1},
        )
        self.assertEqual(resp.status_code, 400)
        detail = resp.json().get("detail")
        self.assertIsNotNone(detail)
        self.assertIn("error", detail)

    def test_webhook_invalid_payload(self):
        client = TestClient(app)
        resp = client.post(
            "/webhook/trade",
            json={"symbol": "EURUSD", "side": "hold", "volume": 0.1},
        )
        # FastAPI returns 422 for validation errors
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()