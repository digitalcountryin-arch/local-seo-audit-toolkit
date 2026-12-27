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

    def test_transition_addresses(self):
        for address in ("64:ff9b::7f00:1","2002:7f00:1::","2001::1"):
            with self.subTest(address=address), patch("public_fetch.socket.getaddrinfo",return_value=[(0,0,0,"",(address,443))]):
                with self.assertRaises(ValueError):
                    resolve_public("example.com")

    def test_socket_pinned_to_resolved_ip(self):
        from public_fetch import PinnedHTTPS
        from unittest.mock import Mock
        context=Mock()
        conn=PinnedHTTPS("example.com",443,timeout=5,context=context)
        with patch("public_fetch.resolve_public",return_value="8.8.8.8"), patch("public_fetch.socket.create_connection") as connect:
            conn.connect()
            connect.assert_called_once_with(("8.8.8.8",443),timeout=5)
            context.wrap_socket.assert_called_once_with(connect.return_value,server_hostname="example.com")

    def test_transport_never_follows_redirects(self):
        from unittest.mock import Mock
        response=Mock(status=302)
        response.getheaders.return_value=[("Location","https://127.0.0.1/")]
        response.getheader.return_value="identity"
        response.read1.return_value=b""
        with patch("public_fetch.PinnedHTTPS") as conn:
            conn.return_value.getresponse.return_value=response
            status,headers,_=fetch_public("https://example.com/")
            self.assertEqual(status,302)
            self.assertEqual(headers["location"],"https://127.0.0.1/")
            conn.return_value.request.assert_called_once()
            conn.return_value.close.assert_called_once()

    def test_response_size_limit(self):
        from unittest.mock import Mock
        response=Mock(status=200)
        response.getheaders.return_value=[]
        response.getheader.return_value="identity"
        response.read1.side_effect=[b"x"*65536]*16+[b"x"]
        with patch("public_fetch.PinnedHTTPS") as conn:
            conn.return_value.getresponse.return_value=response
            with self.assertRaisesRegex(ValueError,"too large"):
                fetch_public("https://example.com/")
            conn.return_value.close.assert_called_once()
