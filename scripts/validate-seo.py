#!/usr/bin/env python3
"""Validate generated JSON-LD blocks before publishing the site."""
import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "_site"

class JsonLdParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_jsonld = False
        self.buffer = []
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            attrs = dict(attrs)
            self.in_jsonld = attrs.get("type", "").lower() == "application/ld+json"
            if self.in_jsonld:
                self.buffer = []

    def handle_data(self, data):
        if self.in_jsonld:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self.in_jsonld:
            self.blocks.append("".join(self.buffer))
            self.in_jsonld = False
            self.buffer = []

checked = 0
for page in ROOT.rglob("*.html"):
    parser = JsonLdParser()
    parser.feed(page.read_text(encoding="utf-8"))
    for index, block in enumerate(parser.blocks, 1):
        try:
            json.loads(block)
        except json.JSONDecodeError as error:
            raise SystemExit(f"Invalid JSON-LD in {page} block {index}: {error}")
        checked += 1

if checked == 0:
    raise SystemExit("No JSON-LD blocks found in generated HTML.")
print(f"JSON-LD validation passed: {checked} structured-data blocks parsed.")
