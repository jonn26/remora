"""Validate all internal page and file destinations, feeds and downloadable archives."""

import re
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value:
                self.links.append(value)


def validate(root, local):
    if not (root / "index.html").is_file():
        raise ValueError("No home page")
    for page in root.glob("*.html"):
        text = page.read_text()
        if (
            "@@" in text
            or "PRIVATE KEY" in text
            or ("Private draft" in text and not local)
        ):
            raise ValueError("Unexpected page content " + page.name)
        parser = Links()
        parser.feed(text)
        for href in parser.links:
            url = urlsplit(href)
            if url.scheme == "https" or not url.path:
                continue
            dest = (root / unquote(url.path)).resolve()
            if url.scheme or not dest.is_relative_to(root) or not dest.is_file():
                raise ValueError(f"Invalid destination {href} in {page.name}")
    for item in ET.parse(root / "feed.xml").iterfind("./channel/item/link"):
        if not (root / urlsplit(item.text).path.split("/")[-1]).is_file():
            raise ValueError("Missing feed destination")
    private = re.compile(
        rb"/home/[^/\s]+/|/Users/[\w.-]+/|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----"
    )
    for bundle in (root / "files").glob("*.zip"):
        with zipfile.ZipFile(bundle) as z:
            if "LICENSE.md" not in z.namelist():
                raise ValueError("Missing license in " + bundle.name)
            for name in z.namelist():
                if private.search(z.read(name)):
                    raise ValueError("Review archived source " + name)
    for f in root.rglob("*"):
        if not f.is_file() or f.suffix == ".zip" or (local and f.name == "feed.xml"):
            continue
        if private.search(f.read_bytes()):
            raise ValueError("Private path or credential in " + f.name)
