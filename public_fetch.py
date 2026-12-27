"""Bounded HTTPS transport; no redirects, proxies, cookies or credentials."""
import http.client
import ipaddress
import socket
import ssl
from time import monotonic
from urllib.parse import urlsplit

def resolve_public(host):
    addresses = {item[4][0] for item in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
    if not addresses:
        raise ValueError("No addresses")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip,"ipv4_mapped",None):
            raise ValueError("Non-public address")
        if ip.version == 6 and (ip.sixtofour or ip.teredo or any(ip in net for net in (
            ipaddress.ip_network("64:ff9b::/96"), ipaddress.ip_network("64:ff9b:1::/48"),
            ipaddress.ip_network("2001::/23")))):
            raise ValueError("Transition address not allowed")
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

def validate_url(url):
    if not isinstance(url,str) or len(url)>2048 or any(ord(c)<33 or ord(c)>126 for c in url) or chr(92) in url:
        raise ValueError("Invalid URL")
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.port not in (None,443) or p.fragment:
        raise ValueError("Only public HTTPS URLs on port 443")
    return p

def fetch_public(url):
    p=validate_url(url)
    deadline=monotonic()+10
    conn=PinnedHTTPS(p.hostname,443,timeout=5,context=ssl.create_default_context())
    try:
        path=p.path or "/"
        if p.query:
            path+="?"+p.query
        conn.request("GET",path,headers={"User-Agent":"DigitalCountryCrawler/0.1","Accept-Encoding":"identity","Connection":"close"})
        response=conn.getresponse()
        headers={}
        for key,value in response.getheaders():
            key=key.lower()
            headers[key]=headers[key]+", "+value if key in headers else value
        if response.getheader("Content-Encoding","identity").lower()!="identity":
            raise ValueError("Unsupported encoding")
        body=bytearray()
        while True:
            if monotonic()>=deadline:
                raise TimeoutError("Response deadline")
            chunk=response.read1(min(65536,1048577-len(body)))
            if not chunk:
                break
            body.extend(chunk)
            if len(body)>1048576:
                raise ValueError("Response too large")
        body=bytes(body)
        return response.status,headers,body
    finally:
        conn.close()
