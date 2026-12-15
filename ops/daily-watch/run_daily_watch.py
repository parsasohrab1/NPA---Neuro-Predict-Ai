#!/usr/bin/env python3
"""NeuroPredict-AI daily product watch (stdlib only).

Steps:
  (a) smoke checks already run by the workflow / local shell
  (b) dependency outdated + optional audit summary
  (c) competitor / technology watch via public Atom feeds + HTML headlines
  (d) refresh maturity scorecard footer
  (e) write report under ops/daily-watch/out/ for artifact upload

No API keys required for basic mode.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
UA = "NPA-daily-watch/1.0 (+https://github.com/parsasohrab1/NPA---Neuro-Predict-Ai; research-bot)"


class TitleCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self.title = ""
        self.headings: list[str] = []
        self._in_h = False
        self._buf = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
            self._buf = ""
        if tag in {"h1", "h2", "h3"}:
            self._in_h = True
            self._buf = ""

    def handle_endtag(self, tag):
        if tag == "title" and self._in_title:
            self._in_title = False
            self.title = re.sub(r"\s+", " ", self._buf).strip()
        if tag in {"h1", "h2", "h3"} and self._in_h:
            self._in_h = False
            text = re.sub(r"\s+", " ", self._buf).strip()
            if text and len(text) < 200:
                self.headings.append(text)

    def handle_data(self, data):
        if self._in_title or self._in_h:
            self._buf += data


def fetch(url: str, timeout: int = 25) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.getcode(), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() if e.fp else b""
    except Exception as e:  # noqa: BLE001 — network soft-fail
        return 0, str(e).encode()


def parse_atom(data: bytes, limit: int = 5) -> list[dict]:
    items: list[dict] = []
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return items
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall("a:entry", ns)[:limit]:
        title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
        updated = (entry.findtext("a:updated", default="", namespaces=ns) or "").strip()
        link = ""
        for ln in entry.findall("a:link", ns):
            if ln.get("rel") in (None, "alternate"):
                link = ln.get("href") or ""
                break
        if title:
            items.append({"title": title, "updated": updated, "link": link})
    if items:
        return items
    # RSS fallback
    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        if title:
            items.append({"title": title, "updated": pub, "link": link})
    return items


def run_cmd(cmd: list[str], cwd: Path | None = None) -> dict:
    try:
        p = subprocess.run(
            cmd,
            cwd=str(cwd or ROOT),
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        return {
            "cmd": " ".join(cmd),
            "returncode": p.returncode,
            "stdout_tail": (p.stdout or "")[-4000:],
            "stderr_tail": (p.stderr or "")[-2000:],
        }
    except Exception as e:  # noqa: BLE001
        return {"cmd": " ".join(cmd), "returncode": 1, "stdout_tail": "", "stderr_tail": str(e)}


def dependency_checks() -> dict:
    backend = ROOT / "backend"
    results = {
        "pip_outdated": run_cmd(
            [sys.executable, "-m", "pip", "list", "--outdated", "--format=json"],
            cwd=backend,
        ),
        "pip_audit": None,
        "npm_outdated": None,
        "npm_audit": None,
    }
    # pip-audit may not be installed locally; soft-fail
    results["pip_audit"] = run_cmd(
        [sys.executable, "-m", "pip_audit", "-r", "requirements.txt", "--format", "json"],
        cwd=backend,
    )
    frontend = ROOT / "frontend"
    if (frontend / "package.json").exists():
        results["npm_outdated"] = run_cmd(["npm", "outdated", "--json"], cwd=frontend)
        results["npm_audit"] = run_cmd(["npm", "audit", "--json"], cwd=frontend)
    return results


def competitor_watch(cfg: dict) -> dict:
    out: dict = {"competitors": [], "tech_feeds": [], "search_pages": []}
    for c in cfg.get("competitors", []):
        entry = {"name": c["name"], "notes": c.get("notes", ""), "pages": []}
        for key in ("news", "homepage"):
            url = c.get(key)
            if not url:
                continue
            code, body = fetch(url)
            page = {"url": url, "status": code}
            if code and code < 400 and body:
                parser = TitleCollector()
                try:
                    parser.feed(body.decode("utf-8", errors="ignore"))
                except Exception:  # noqa: BLE001
                    pass
                page["title"] = parser.title
                page["headings"] = parser.headings[:8]
            else:
                page["error"] = body[:300].decode("utf-8", errors="ignore")
            entry["pages"].append(page)
        out["competitors"].append(entry)

    for src in cfg.get("tech_sources", []):
        code, body = fetch(src["url"])
        feed = {"name": src["name"], "url": src["url"], "status": code, "items": []}
        if code and code < 400:
            feed["items"] = parse_atom(body)
        else:
            feed["error"] = body[:300].decode("utf-8", errors="ignore")
        out["tech_feeds"].append(feed)

    for url in cfg.get("search_urls", []):
        code, body = fetch(url)
        page = {"url": url, "status": code}
        if code and code < 400 and body:
            parser = TitleCollector()
            try:
                parser.feed(body.decode("utf-8", errors="ignore"))
            except Exception:  # noqa: BLE001
                pass
            page["title"] = parser.title
            page["headings"] = parser.headings[:6]
        out["search_pages"].append(page)
    return out


def summarize_markdown(report: dict) -> str:
    lines = [
        f"# Daily product watch — {report['product']}",
        "",
        f"- Generated (UTC): `{report['generated_utc']}`",
        f"- TRL: **{report['trl_current']}**",
        f"- Clinical use allowed: **{report['clinical_use_allowed']}**",
        "",
        "## Smoke / dependency",
        "",
        f"- Smoke script: exit `{report['smoke'].get('returncode')}`",
        f"- pip outdated exit: `{report['deps']['pip_outdated'].get('returncode')}`",
        f"- pip-audit exit: `{report['deps']['pip_audit'].get('returncode') if report['deps'].get('pip_audit') else 'n/a'}`",
        "",
        "## Competitor / technology watch",
        "",
    ]
    for c in report["watch"]["competitors"]:
        lines.append(f"### {c['name']}")
        lines.append(f"_{c.get('notes', '')}_")
        for p in c["pages"]:
            lines.append(f"- `{p.get('status')}` {p['url']} — {p.get('title') or p.get('error', '')[:120]}")
            for h in p.get("headings") or []:
                lines.append(f"  - {h}")
        lines.append("")
    lines.append("### Tech feeds")
    for f in report["watch"]["tech_feeds"]:
        lines.append(f"- **{f['name']}** (`{f.get('status')}`)")
        for it in f.get("items") or []:
            lines.append(f"  - {it.get('updated', '')[:10]} {it.get('title')} {it.get('link', '')}")
        if f.get("error"):
            lines.append(f"  - error: {f['error'][:160]}")
    lines.append("")
    lines.append("## Maturity reminders")
    lines.append("")
    lines.append("- Do **not** claim clinical accuracy.")
    lines.append("- Research use only until FDA/CE/IFDA clearance + validation.")
    lines.append("- See `ops/daily-watch/maturity-scorecard.md`.")
    lines.append("")
    return "\n".join(lines)


def update_scorecard(generated_utc: str, smoke_rc: int, watch_ok: bool) -> None:
    path = HERE / "maturity-scorecard.md"
    text = path.read_text(encoding="utf-8")
    block = (
        "## Last automated run\n\n"
        f"- UTC: `{generated_utc}`\n"
        f"- Smoke exit: `{smoke_rc}`\n"
        f"- Competitor/tech watch completed: `{watch_ok}`\n"
        f"- TRL claim unchanged: **3–4** (clinical use still forbidden)\n"
    )
    if "## Last automated run" in text:
        text = re.sub(
            r"## Last automated run\n.*",
            block.rstrip() + "\n",
            text,
            count=1,
            flags=re.S,
        )
    else:
        text = text.rstrip() + "\n\n" + block
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-deps", action="store_true")
    parser.add_argument("--skip-watch", action="store_true")
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    smoke = run_cmd(["bash", str(HERE / "smoke_checks.sh")])
    deps = {"pip_outdated": {"returncode": 0, "stdout_tail": "skipped", "stderr_tail": "", "cmd": ""}, "pip_audit": None}
    if not args.skip_deps:
        deps = dependency_checks()

    watch = {"competitors": [], "tech_feeds": [], "search_pages": []}
    watch_ok = False
    if not args.skip_watch:
        watch = competitor_watch(cfg)
        watch_ok = True

    report = {
        "product": cfg["product"],
        "slug": cfg["slug"],
        "trl_current": cfg["trl_current"],
        "clinical_use_allowed": cfg["clinical_use_allowed"],
        "generated_utc": generated,
        "smoke": smoke,
        "deps": deps,
        "watch": watch,
        "disclaimer": (
            "NeuroPredict-AI is TRL 3-4. Research use only. Not for clinical diagnosis. "
            "No clinical accuracy claimed."
        ),
    }

    (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = summarize_markdown(report)
    (OUT / "report.md").write_text(md, encoding="utf-8")
    update_scorecard(generated, smoke.get("returncode", 1), watch_ok)
    print(md)
    # Non-zero only if smoke failed; watch soft-fails inside JSON
    return int(smoke.get("returncode") or 0)


if __name__ == "__main__":
    raise SystemExit(main())
