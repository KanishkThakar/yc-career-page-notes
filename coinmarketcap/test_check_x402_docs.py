import unittest
from check_x402_docs import lint
class T(unittest.TestCase):
    def test_old_rest_host(self): self.assertEqual(len(lint('GET https://pro.coinmarketcap.com/x402/v3/cryptocurrency/quotes/latest?id=1')), 1)
    def test_new_rest_host(self): self.assertEqual(lint('GET https://pro-api.coinmarketcap.com/x402/v3/cryptocurrency/quotes/latest?id=1'), [])
    def test_singular_listing(self): self.assertTrue(any('unknown x402 route' in e for e in lint('Use `/x402/v3/cryptocurrency/listing/latest`')))
    def test_plural_listings(self): self.assertEqual(lint('Use `/x402/v3/cryptocurrency/listings/latest`'), [])
    def test_old_mcp(self): self.assertEqual(len(lint('"url": "https://pro.coinmarketcap.com/x402/mcp"')), 1)
    def test_new_mcp(self): self.assertEqual(lint('"url": "https://mcp.coinmarketcap.com/x402/mcp"'), [])
    def test_non_x402_ignored(self): self.assertEqual(lint('https://pro-api.coinmarketcap.com/v1/cryptocurrency/map'), [])
if __name__ == '__main__': unittest.main(verbosity=2)
