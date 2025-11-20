import unittest

from app.broker.fake import FakeBrokerClient
from app.services import TradingService
from app.models import TradeWebhook


class TestTradingService(unittest.TestCase):
    def test_success(self):
        client = FakeBrokerClient()
        service = TradingService(client)
        payload = TradeWebhook(symbol="EURUSD", side="buy", volume=0.5)
        result = service.execute_from_webhook(payload)
        self.assertTrue(result.success)
        self.assertIsNotNone(result.broker_order_id)
        self.assertIsNone(result.error)
        self.assertEqual(len(client.orders), 1)

    def test_disallowed_symbol(self):
        client = FakeBrokerClient()
        service = TradingService(client)
        payload = TradeWebhook(symbol="FOOBAR", side="buy", volume=0.5)
        result = service.execute_from_webhook(payload)
        self.assertFalse(result.success)
        self.assertIsNotNone(result.error)
        self.assertEqual(len(client.orders), 0)

    def test_volume_limit(self):
        client = FakeBrokerClient()
        service = TradingService(client)
        # Use a volume above the configured max (50) to ensure rejection
        payload = TradeWebhook(symbol="EURUSD", side="buy", volume=100.0)
        result = service.execute_from_webhook(payload)
        self.assertFalse(result.success)
        self.assertIsNotNone(result.error)
        self.assertEqual(len(client.orders), 0)


if __name__ == "__main__":
    unittest.main()