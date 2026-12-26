"""Build or verify the self-contained dashboard and its Cloudflare Worker."""
import argparse
import base64
import gzip
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
HTML = DIST / "neuropredict-dashboard.html"
WORKER = DIST / "worker.js"
SCRIPTS = (
    "src/data/data.js",
    "src/data/synthetic.js",
    "src/data/voice.js",
    "src/data/mri-preview.js",
    "src/components/import.js",
    "src/app.js",
)
TOKEN = "__PACKED_HTML__"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r}")
    return text.replace(old, new)


def render():
    html = read("index.html")
    css = read("src/styles/style.css")
    for font in ("IRNazanin.ttf", "IRNazaninBold.ttf"):
        data = base64.b64encode((ROOT / "assets" / "fonts" / font).read_bytes()).decode("ascii")
        css = replace_once(css, f"url('../../assets/fonts/{font}')", f"url('data:font/ttf;base64,{data}')")
    html = replace_once(html, '<link rel="stylesheet" href="./src/styles/style.css">', '<style>\n' + css + '\n</style>')
    brand = read("assets/brand.svg").strip()
    icon = "data:image/svg+xml," + quote(brand, safe="")
    html = replace_once(html, 'href="./assets/brand.svg"', f'href="{icon}"')
    for size in (44, 40):
        html = replace_once(html, f'<img src="./assets/brand.svg" alt="" width="{size}" height="{size}">', brand)
    scripts = []
    for path in SCRIPTS:
        html = replace_once(html, f'  <script defer src="./{path}"></script>\n', '')
        scripts.append("<script>\n" + read(path).replace("</script", "<\\/script") + "\n</script>")
    return replace_once(html, "</body>", "\n".join(scripts) + "\n</body>").encode("utf-8")


def verify(html, template):
    if HTML.read_bytes() != html:
        raise ValueError("Portable HTML is stale; run npm run build")
    prefix, suffix = template.split(TOKEN)
    worker = WORKER.read_text(encoding="utf-8")
    if not worker.startswith(prefix) or not worker.endswith(suffix):
        raise ValueError("Worker differs from its template; run npm run build")
    packed = worker[len(prefix):len(worker) - len(suffix)] if suffix else worker[len(prefix):]
    if gzip.decompress(base64.b64decode(packed, validate=True)) != html:
        raise ValueError("Worker HTML differs from portable HTML; run npm run build")
    # Compare decompressed bytes, not compressed bytes across Python/zlib versions.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify existing build outputs without writing")
    args = parser.parse_args()
    html = render()
    template = read("src/worker/worker.template.js")
    if template.count(TOKEN) != 1:
        raise ValueError("Worker template must contain exactly one packing token")
    if not args.check:
        DIST.mkdir(parents=True, exist_ok=True)
        HTML.write_bytes(html)
        packed = base64.b64encode(gzip.compress(html, mtime=0)).decode("ascii")
        WORKER.write_text(template.replace(TOKEN, packed), encoding="utf-8")
    verify(html, template)
    print("Portable HTML and Worker verified")


if __name__ == "__main__":
    main()
