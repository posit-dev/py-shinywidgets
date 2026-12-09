"""Generate the favicon and the social card (the link-preview image) from the hex logo.

    uv run --no-sync python website/_tools/make_brand_images.py

The card is a still of the landing hero: the tilted wall of widget screenshots
(make_landing_images.py's wall tiles), the hex, and the headline. Re-run this after
changing assets/logo.svg, the headline, or the wall tiles.
"""

from __future__ import annotations

import base64
from pathlib import Path

from make_landing_images import WALL
from playwright.sync_api import Page, sync_playwright

WEBSITE = Path(__file__).resolve().parents[1]
ASSETS = WEBSITE / "assets"
LOGO = ASSETS / "logo.svg"
WALL_IMG = ASSETS / "landing/img"

# 1200x630 is the 1.91:1 size Facebook, LinkedIn, and X all show uncropped.
CARD_SIZE = (1200, 630)
# Square, and a multiple of 48px, as Google's search results require.
FAVICON_SIZE = 192


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(device_scale_factor=1)
        write_card(page, ASSETS / "social-card.png")
        write_favicon(page, ASSETS / "favicon.png")
        browser.close()


def write_card(page: Page, out: Path) -> None:
    width, height = CARD_SIZE
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(card_html(), wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=out)
    print(f"wrote {out.relative_to(WEBSITE)}")


def write_favicon(page: Page, out: Path) -> None:
    page.set_viewport_size({"width": FAVICON_SIZE, "height": FAVICON_SIZE})
    page.set_content(
        "<style>html,body{margin:0;background:transparent}"
        "img{display:block;width:100vw;height:100vh;object-fit:contain}</style>"
        f'<img src="{data_uri(LOGO)}">',
        wait_until="load",
    )
    page.screenshot(path=out, omit_background=True)
    print(f"wrote {out.relative_to(WEBSITE)}")


def card_html() -> str:
    cols = [WALL[i::6] for i in range(6)]
    wall = "".join(
        '<div class="col">'
        + "".join(
            f'<div class="tile" style="background-image:url({data_uri(WALL_IMG / f"wall-{slug}.webp")})"></div>'
            for slug in col
        )
        + "</div>"
        for col in cols
    )
    return f"""<!DOCTYPE html>
<html><head>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@700&family=JetBrains+Mono:wght@400&display=block">
<style>
  html, body {{ margin: 0; width: 100vw; height: 100vh; overflow: hidden; background: #07080c; }}
  .wall {{ position: absolute; inset: -20% -8%; display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px;
    transform: rotate(-8deg) scale(1.1); opacity: .55; }}
  .col {{ display: flex; flex-direction: column; gap: 12px; }}
  .col:nth-child(even) {{ transform: translateY(-90px); }}
  .tile {{ aspect-ratio: 4/3; border-radius: 10px; background-size: cover; background-position: center;
    border: 1px solid rgba(255, 255, 255, .06); }}
  .veil {{ position: absolute; inset: 0;
    background: linear-gradient(90deg, rgba(7, 8, 12, .55) 0%, rgba(7, 8, 12, .93) 38%, rgba(7, 8, 12, .93) 100%); }}
  .copy {{ position: absolute; inset: 0; display: flex; align-items: center; gap: 64px; padding: 0 80px; }}
  .hex {{ height: 410px; flex: none; filter: drop-shadow(0 20px 40px rgba(0, 0, 0, .7)); }}
  h1 {{ margin: 0; font: 700 70px/1.0 "Space Grotesk", sans-serif; letter-spacing: -.035em; color: #eef0f6; }}
  .url {{ margin-top: 30px; font: 400 24px "JetBrains Mono", monospace; color: #7cf2c9; }}
</style></head>
<body>
  <div class="wall">{wall}</div>
  <div class="veil"></div>
  <div class="copy">
    <img class="hex" src="{data_uri(LOGO)}">
    <div>
      <h1>Bring your Jupyter widgets to Shiny.</h1>
      <div class="url">shinywidgets.org</div>
    </div>
  </div>
</body></html>"""


def data_uri(path: Path) -> str:
    """Pages built with set_content() can't load file:// URLs, so images are inlined."""
    mime = {".svg": "image/svg+xml", ".webp": "image/webp"}[path.suffix]
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


if __name__ == "__main__":
    main()
