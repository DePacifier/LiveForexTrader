import unittest
from pydantic import ValidationError

from app.models import TradeWebhook


class TestTradeWebhook(unittest.TestCase):
    def test_valid(self):
        payload = {
            "symbol": "eurusd",
            "side": "buy",
            "volume": 0.1,
        }
        model = TradeWebhook(**payload)
        self.assertEqual(model.symbol, "EURUSD")
        self.assertEqual(model.side, "buy")
        self.assertEqual(model.volume, 0.1)
        self.assertIsNone(model.tp)
        self.assertIsNone(model.sl)

    def test_invalid_side(self):
        for side in ["hold", "BUYSELL", ""]:
            payload = {
                "symbol": "GBPUSD",
                "side": side,
                "volume": 0.1,
            }
            with self.assertRaises(ValidationError):
                TradeWebhook(**payload)

    def test_invalid_volume(self):
        for volume in [0, -1.0]:
            payload = {
                "symbol": "GBPUSD",
                "side": "buy",
                "volume": volume,
            }
            with self.assertRaises(ValidationError):
                TradeWebhook(**payload)

    def test_invalid_order_type(self):
        payload = {
            "symbol": "GBPUSD",
            "side": "buy",
            "volume": 0.1,
            "order_type": "limit",
        }
        with self.assertRaises(ValidationError):
            TradeWebhook(**payload)


if __name__ == "__main__":
    unittest.main()