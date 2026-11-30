import unittest

from app.heavy_sdk import HeavyClient


class IntegrationTests(unittest.TestCase):
    def test_heavy_client_score(self) -> None:
        self.assertEqual(HeavyClient().score(4), 8)
