"""Apply the Okai assets to the packaged Euro-Office 9.3.8 editor."""

import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

engine, patches = map(Path, sys.argv[1:])
example = engine.with_name("documentserver-example")
editors = ("documenteditor", "spreadsheeteditor", "presentationeditor", "pdfeditor")
asset_hash = hashlib.sha256()


def replace_asset(target, content):
    target.write_bytes(content)
    asset_hash.update(content)
    compressed = target.with_suffix(target.suffix + ".gz")
    if compressed.exists():
        compressed.write_bytes(gzip.compress(content, mtime=0))


def update_locale(target, changes):
    locale = json.loads(target.read_text())
    locale.update(json.loads(changes.read_text()))
    replace_asset(target, (json.dumps(locale, ensure_ascii=False) + "\n").encode())


def ribbon_overrides(source):
    # The 9.3.8 toolbar renders <svg><use> in place of the older icon spans.
    # Match only names with an Okai replacement, preserving the native fallback.
    css = source.read_text()
    artwork = re.findall(
        r"\.icon\.([\w-]+) \{\s*background-image: var\((--[\w-]+)\)",
        css,
    )
    if not artwork:
        raise SystemExit(f"No ribbon icons found in {source}")
    selectors = [
        (f'.btn-toolbar svg.icon:has(> use[href="#{name}"])', variable)
        for name, variable in artwork
    ]
    overrides = [
        f"{selector} {{ background-image: var({variable}); }}"
        for selector, variable in selectors
    ]
    matched = ",\n".join(selector for selector, _ in selectors)
    symbols = ",\n".join(f"{selector} > use" for selector, _ in selectors)
    return (
        css + "\n@media (forced-colors: none) {\n" + "\n".join(overrides)
        + f"\n{matched} {{ background-position: center; background-repeat: no-repeat; background-size: contain; }}"
        + f"\n{symbols} {{ visibility: hidden; }}\n}}\n"
    ).encode()


for editor in editors:
    folder = Path("web-apps/apps") / editor / "main"
    locale = folder / "locale/pt.json"
    update_locale(engine / locale, patches / locale)
    css = engine / folder / "app.css"
    ribbon_css = ribbon_overrides(patches / "ribbon-icons" / (editor + ".css"))
    replace_asset(css, css.read_bytes() + b"\n/* Okai Docs ribbon icons */\n" + ribbon_css)

# The Euro-Office release already contains the page number and wrapping fix.
app = (engine / "web-apps/apps/documenteditor/main/app.js").read_text()
if (
    app.count('class="item-pagenumber"><svg') != 1
    or app.count('class="icon uni-scale options__icon combo-wrap-item"><use') != 3
):
    raise SystemExit("Euro-Office build is missing the four DOCX picker templates")

api_dir = Path("web-apps/apps/api/documents")
api_source = (patches / api_dir / "api.js").read_bytes()
replace_asset(engine / api_dir / "api.js.tpl", api_source.replace(b"{{PRODUCT_VERSION}}", b"9.3.8"))
for name in ("preload.html", "cache-scripts.html"):
    target = engine / api_dir / name
    html = target.read_text()
    html = re.sub(r"<title>.*?</title>", "<title>Okai Docs</title>", html, count=1)
    html = "\n".join(line for line in html.split("\n") if "/visio/" not in line)
    replace_asset(target, html.encode())

formats = engine / "document-formats/onlyoffice-docs-formats.json"
declared_formats = json.loads(formats.read_text())
enabled_formats = [entry for entry in declared_formats if entry["type"] != "diagram"]
replace_asset(formats, (json.dumps(enabled_formats, ensure_ascii=False) + "\n").encode())

for relative in ("welcome/index.html", "info/index.html", "welcome/docker.html"):
    target = example / relative if relative.endswith("docker.html") else engine / "server" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(patches / "branding" / relative, target)

for directory in (engine / "web-apps/apps/visioeditor", engine / "sdkjs/visio"):
    if directory.is_dir():
        shutil.rmtree(directory)

for locale in (engine / "web-apps/apps").glob("**/locale/*.json"):
    if locale.name != "pt.json":
        locale.unlink()

for help_dir in (engine / "web-apps/apps").glob("**/resources/help"):
    for child in help_dir.iterdir():
        if child.name != "pt":
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()

print(asset_hash.hexdigest()[:32])
