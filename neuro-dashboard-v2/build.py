"""Build the portable, self-contained dashboard from its source files."""
from pathlib import Path
from urllib.parse import quote
import base64
import gzip

p = Path(__file__).resolve().parent
html = (p / "index.html").read_text(encoding="utf-8")
css = (p / "style.css").read_text(encoding="utf-8")
for font_name in ("IRNazanin.ttf", "IRNazaninBold.ttf"):
    font_data = base64.b64encode((p / "assets" / "fonts" / font_name).read_bytes()).decode("ascii")
    css = css.replace(f"url('./assets/fonts/{font_name}')", f"url('data:font/ttf;base64,{font_data}')")
html = html.replace('<link rel="stylesheet" href="./style.css">', '<style>\\n' + css + '\\n</style>')
brand = (p / "brand.svg").read_text(encoding="utf-8").strip()
icon_url = "data:image/svg+xml," + quote(brand, safe="")
html = html.replace('href="./brand.svg"', 'href="' + icon_url + '"')
for size in (44, 40):
    html = html.replace(f'<img src="./brand.svg" alt="" width="{size}" height="{size}">', brand)
scripts = []
for name in ("data.js", "synthetic.js", "voice.js", "mri-preview.js", "import.js", "app.js"):
    html = html.replace(f'  <script defer src="./{name}"></script>\n', '')
    source = (p / name).read_text(encoding="utf-8").replace("</script", "<\\/script")
    scripts.append("<script>\n" + source + "\n</script>")
html = html.replace("</body>", "\n".join(scripts) + "\n</body>")
(p / "neuropredict-dashboard.html").write_text(html, encoding="utf-8")

packed = base64.b64encode(gzip.compress(html.encode("utf-8"), mtime=0)).decode("ascii")
template = (p / "worker.template.js").read_text(encoding="utf-8")
(p / "worker.js").write_text(template.replace("__PACKED_HTML__", packed), encoding="utf-8")
