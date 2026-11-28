"""Build a complete edition offline before replacing the output directory."""
from html import escape as esc
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from explorer import pages
from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]


def build(root=ROOT):
    tool = json.loads((root / "tool.json").read_text())
    source = root / "web"
    output = root / "dist"
    if output.is_symlink() or source.is_symlink() or any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("Unexpected symlink in build paths")
    shell = (source / "index.html").read_text()
    slug = tool["id"]
    if not re.fullmatch(r"[a-z][a-z0-9-]*", slug) or tool["url"] != f"/{slug}/":
        raise ValueError("Invalid tool identity")
    base = "https://coolcode.ca" + tool["url"]
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    with TemporaryDirectory(dir=root) as temporary:
        stage = Path(temporary) / "site"
        shutil.copytree(source, stage)
        seen = set()
        for route, heading, title, description, body in pages(source / "data"):
            if route in seen or (route and not re.fullmatch(r"(?:[a-z0-9-]+/)+", route)):
                raise ValueError(f"Invalid or duplicate route {route}")
            seen.add(route)
            directory = stage / route
            directory.mkdir(exist_ok=True, parents=True)
            canonical = base + route
            prefix = "../" * route.count("/") or "./"
            head = '<script type="module" src="./app.mjs"></script>' if not route else ""
            if route:
                head += f'<link rel="canonical" href="{esc(canonical)}"><meta property="og:title" content="{esc(title)}">'
                head += f'<meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{esc(canonical)}">'
                ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = canonical
            page = shell
            for key, value in dict(TITLE=esc(title), DESCRIPTION=esc(description), PREFIX=prefix, HEAD=head, SLUG=slug,
                                   TOOL=esc(tool["title"]), HEADING=esc(heading), LEAD=esc(description), BODY=body).items():
                page = page.replace("{{" + key + "}}", value)
            if not route:
                page = add_search_metadata(page, tool, category="ReferenceApplication")
            (directory / "index.html").write_text(page, encoding="utf-8")
        if "" not in seen or tool["result_directory"]["path"] not in seen:
            raise ValueError("Missing explorer or result directory")
        ET.ElementTree(sitemap).write(stage / "sitemap.xml", encoding="utf-8", xml_declaration=True)
        (stage / ".nojekyll").touch()
        if output.exists():
            shutil.rmtree(output)
        stage.rename(output)
    print(f"Built {len(seen)} pages for {slug}")


if __name__ == "__main__":
    build()
