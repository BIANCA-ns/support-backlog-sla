"""Print docs/executive_summary.md to a one-page PDF (needs `markdown` and Google Chrome)."""
from pathlib import Path
import shutil, subprocess, tempfile
import markdown

ROOT = Path(__file__).resolve().parents[1]
body = markdown.markdown((ROOT / "docs/executive_summary.md").read_text(), extensions=["tables"])
css = """@page{size:Letter;margin:.45in .65in}body{font:9pt/1.32 system-ui,'Segoe UI',Arial,sans-serif;color:#191919;margin:0}
h1{font-size:18pt;margin:0 0 3pt}h2{font-size:11.5pt;margin:9pt 0 3pt;color:#1757ac}p{margin:0 0 5pt}ul,ol{margin:0 0 4pt;padding-left:15pt}li{margin-bottom:2pt}
table{border-collapse:collapse;width:100%;margin:3pt 0 6pt}th,td{text-align:left;padding:3pt 6pt;border-bottom:.6pt solid #d5d8dd;vertical-align:top}th{color:#5f6368}"""
chrome = next(filter(None, map(shutil.which, ["google-chrome", "chromium", "chrome"])))
with tempfile.TemporaryDirectory() as d:
    h = Path(d) / "s.html"
    h.write_text(f"<!DOCTYPE html><html lang=en><meta charset=utf-8><title>Support backlog summary</title><style>{css}</style>{body}")
    subprocess.run([chrome, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'docs/executive_summary.pdf'}", h.as_uri()], check=True, capture_output=True)
