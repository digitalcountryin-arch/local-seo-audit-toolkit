"""Generate sitemap XML from explicitly supplied metadata, without fetching URLs."""
import argparse
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
IMAGE = "http://www.google.com/schemas/sitemap-image/1.1"
VIDEO = "http://www.google.com/schemas/sitemap-video/1.1"
ET.register_namespace("", NS)
ET.register_namespace("image", IMAGE)
ET.register_namespace("video", VIDEO)

def tag(ns, name):
    return "{"+ns+"}"+name

def url(value):
    if not isinstance(value, str) or len(value) >= 2048 or any(c.isspace() or ord(c)<32 for c in value):
        raise ValueError("Invalid URL")
    p = urlsplit(value)
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password or p.fragment:
        raise ValueError("Expected HTTP(S) URL without credentials or fragments")
    return value

def origin(value):
    p = urlsplit(value)
    return p.scheme, p.hostname, p.port or (443 if p.scheme=="https" else 80)

def generate(kind, entries):
    if kind not in ("index","image","video") or not isinstance(entries,list) or not 1 <= len(entries) <= 50000:
        raise ValueError("Invalid kind or entry count")
    root = ET.Element(tag(NS,"sitemapindex" if kind=="index" else "urlset"))
    seen = set()
    base = None
    for entry in entries:
        loc = url(entry if kind=="index" else entry["loc"])
        if base is None:
            base = origin(loc)
        if origin(loc)!=base or loc in seen:
            raise ValueError("Page locations must be unique and share one origin")
        seen.add(loc)
        node = ET.SubElement(root,tag(NS,"sitemap" if kind=="index" else "url"))
        ET.SubElement(node,tag(NS,"loc")).text = loc
        if kind=="image":
            images = entry["images"]
            if not isinstance(images,list) or not 1<=len(images)<=1000:
                raise ValueError("Expected 1-1000 images per page")
            for image in dict.fromkeys(images):
                ET.SubElement(ET.SubElement(node,tag(IMAGE,"image")),tag(IMAGE,"loc")).text = url(image)
        if kind=="video":
            videos = entry["videos"]
            if not isinstance(videos,list) or not videos:
                raise ValueError("Expected video metadata")
            for video in videos:
                v = ET.SubElement(node,tag(VIDEO,"video"))
                for field in ("thumbnail_loc","title","description"):
                    value = video[field]
                    if field=="thumbnail_loc":
                        value=url(value)
                    elif not isinstance(value,str) or not value.strip() or len(value)>(100 if field=="title" else 2048) or any(ord(c)<32 and c not in "\t\n\r" for c in value):
                        raise ValueError("Invalid video metadata")
                    ET.SubElement(v,tag(VIDEO,field)).text=value
                if not any(video.get(f) for f in ("content_loc","player_loc")):
                    raise ValueError("Video requires content_loc or player_loc")
                for field in ("content_loc","player_loc"):
                    if video.get(field):
                        ET.SubElement(v,tag(VIDEO,field)).text=url(video[field])
    output=ET.tostring(root,encoding="utf-8",xml_declaration=True)
    if len(output)>52428800:
        raise ValueError("Output exceeds 50 MiB")
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["index","image","video"])
    p.add_argument("input")
    p.add_argument("output")
    a=p.parse_args()
    with open(a.input,"rb") as f:
        raw=f.read(52428801)
    if len(raw)>52428800:
        p.error("Input exceeds 50 MiB")
    output=generate(a.kind,json.loads(raw))
    with open(a.output,"wb") as f:
        f.write(output)
