"""Bounded HTTPS transport; no redirects, proxies, cookies or credentials."""
import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit

def resolve_public(host):
    addresses = {item[4][0] for item in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
    if not addresses:
        raise ValueError("No addresses")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip,"ipv4_mapped",None):
            raise ValueError("Non-public address")
    return sorted(addresses)[0]

class PinnedHTTPS(http.client.HTTPSConnection):
    def connect(self):
        address = resolve_public(self.host)
        raw = socket.create_connection((address,443),timeout=self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw,server_hostname=self.host)
        except BaseException:
            raw.close()
            raise

def fetch_public(url):
    if not isinstance(url,str) or len(url)>2048 or any(ord(c)<33 or ord(c)>126 for c in url) or chr(92) in url:
        raise ValueError("Invalid URL")
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.port not in (None,443) or p.fragment:
        raise ValueError("Only public HTTPS URLs on port 443")
    conn=PinnedHTTPS(p.hostname,443,timeout=5,context=ssl.create_default_context())
    try:
        path=p.path or "/"
        if p.query:
            path+="?"+p.query
        conn.request("GET",path,headers={"User-Agent":"DigitalCountryCrawler/0.1","Accept-Encoding":"identity","Connection":"close"})
        response=conn.getresponse()
        headers=dict(response.getheaders())
        if response.getheader("Content-Encoding","identity").lower()!="identity":
            raise ValueError("Unsupported encoding")
        body=response.read(1048577)
        if len(body)>1048576:
            raise ValueError("Response too large")
        return response.status,headers,body
    finally:
        conn.close()
