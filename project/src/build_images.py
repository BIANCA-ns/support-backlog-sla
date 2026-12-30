"""Draw the page backgrounds used by the Tableau workbook (needs Google Chrome).

They hold decoration only: ticket-shaped cards, icons and tab names. Every number in the workbook is live.
Usage: python src/build_images.py
"""
import shutil
import subprocess
import tempfile
from pathlib import Path
from figures import ROOT, FRAME, TAB, CARD, INK, TINT, RED, WHITE, ICONS, figures

OUT = ROOT / "tableau/images"
CHROME = next(filter(None, map(shutil.which, ["google-chrome", "chromium", "chrome"])))
box = lambda x, y, w, h, r, fill: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def ticket(x, y, w, h, fill, n=11, r=16):
    m = y + h / 2
    return (f'<path d="M{x + r} {y}H{x + w - r}a{r} {r} 0 0 1 {r} {r}V{m - n}a{n} {n} 0 0 0 0 {2 * n}V{y + h - r}a{r} {r} 0 0 1 -{r} {r}H{x + r}'
            f'a{r} {r} 0 0 1 -{r} -{r}V{m + n}a{n} {n} 0 0 0 0 -{2 * n}V{y + r}a{r} {r} 0 0 1 {r} -{r}z" fill="{fill}"/>')


def tabs(active):
    out = ""
    for i, k in enumerate(ICONS):
        y, on = 84 + i * 104, i == active
        out += f'<path d="M1200 {y}h80a16 16 0 0 1 16 16v60a16 16 0 0 1 -16 16h-80z" fill="{CARD if on else TAB}"/>'
        out += (f'<g transform="translate(1234 {y + 14}) scale(1.2)" fill="none" stroke="{INK if on else "#d6e8e6"}" stroke-width="2" '
                f'stroke-linecap="round" stroke-linejoin="round">{ICONS[k]}</g>'
                f'<text x="1248" y="{y + 74}" font-family="Arial, Liberation Sans, sans-serif" font-size="15" font-weight="700" text-anchor="middle" fill="{INK if on else "#d6e8e6"}">{k}</text>')
    return out


def plan(after):
    f = figures(); w = 344 * f["hold"] / (f["hold"] + f["clear"])
    out = box(34, 84, 726, 622, 20, CARD) + box(780, 84, 400, 200, 20, CARD) + box(62, 140, 330, 40, 20, TINT) + box(62 + 150 * after, 140, 150 + 30 * after, 40, 20, INK)
    out += "".join(box(62 + i * 224, 194, 214, 66, 14, TINT if i else INK) for i in range(3))
    out += box(808, 146, w - 2, 56, 12, INK) + box(808 + w + 2, 146, 344 - w - 2, 56, 12, RED)
    for i in range(3):
        y = 332 + i * 128
        out += ticket(780, y, 400, 118, RED if i == 2 else CARD) + f'<path d="M1046 {y + 60}h20m-7 -6l7 6l-7 6" fill="none" stroke="{WHITE if i == 2 else INK}" stroke-width="2.5"/>'
    return out + tabs(2)


PAGES = {
    "bg-queue": "".join(ticket(34 + i * 896 / 3, 84, 250, 140, RED if i == 3 else CARD) for i in range(4)) + box(34, 244, 726, 462, 20, CARD) + box(780, 244, 400, 462, 20, CARD) + tabs(0),
    "bg-cause": box(34, 84, 606, 622, 20, CARD) + box(660, 84, 520, 300, 20, CARD) + box(660, 404, 520, 302, 20, CARD) + tabs(1),
    "bg-plan": plan(0), "bg-plan-after": plan(1)}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in PAGES.items():
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "p.html"
            page.write_text(f'<body style="margin:0"><svg xmlns="http://www.w3.org/2000/svg" width="1300" height="760" style="display:block">{box(0, 0, 1300, 760, 0, FRAME)}{svg}</svg></body>')
            subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=2", "--window-size=1300,760",
                            f"--screenshot={OUT / name}.png", page.as_uri()], check=True, capture_output=True, timeout=60)
    print(len(PAGES), "images")
