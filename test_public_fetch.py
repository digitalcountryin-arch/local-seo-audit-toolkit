import unittest
from unittest.mock import patch
from public_fetch import resolve_public, fetch_public

class PublicFetchTests(unittest.TestCase):
    def test_private_addresses(self):
        for address in ("127.0.0.1","10.0.0.1","169.254.169.254","192.168.1.1","::1","fc00::1","::ffff:127.0.0.1","224.0.0.1","100.64.0.1"):
            with self.subTest(address=address), patch("public_fetch.socket.getaddrinfo",return_value=[(0,0,0,"",(address,443))]):
                with self.assertRaises(ValueError):
                    resolve_public("example.com")
    def test_mixed_dns(self):
        with patch("public_fetch.socket.getaddrinfo",return_value=[(0,0,0,"",("8.8.8.8",443)),(0,0,0,"",("127.0.0.1",443))]):
            with self.assertRaises(ValueError):
                resolve_public("example.com")
    def test_public_dns(self):
        with patch("public_fetch.socket.getaddrinfo",return_value=[(0,0,0,"",("8.8.8.8",443))]):
            self.assertEqual(resolve_public("example.com"),"8.8.8.8")
    def test_invalid_urls(self):
        for url in ("http://example.com","https://user@example.com","https://example.com:8080","https://example.com/#x","file:///etc/passwd","https://example.com/\n"):
            with self.subTest(url=url), patch("public_fetch.socket.getaddrinfo") as dns:
                with self.assertRaises(ValueError):
                    fetch_public(url)
                dns.assert_not_called()
