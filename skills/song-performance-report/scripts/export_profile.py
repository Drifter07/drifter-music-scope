"""Print an offline profile to one continuous page and render that page as a PNG."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright
import fitz


def export(html, out, executable=None):
    if out.exists():
        raise ValueError("Choose a new export directory.")
    with sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=executable)
        page = browser.new_page(viewport={"width": 1056, "height": 1100}, offline=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.emulate_media(media="print")
        page.goto(html.resolve().as_uri())
        page.evaluate("document.fonts.ready")
        page.evaluate("Promise.all([...document.images].map(i => i.decode()))")
        if errors or not page.evaluate("window.reportReady && !!document.querySelector('#sheet .practice')"):
            raise ValueError("Use a locally built profile and resolve rendering errors.")
        sheet = page.locator("#sheet")
        height = sheet.evaluate("el => Math.ceil(el.getBoundingClientRect().height)")
        if sheet.evaluate("el => el.scrollWidth > el.clientWidth") or height > 6000:
            raise ValueError("Review title wrapping, long text and section count before exporting.")
        page.add_style_tag(content="@page{size:1056px " + str(height + 2) + "px;margin:0}")
        pdf = page.pdf(prefer_css_page_size=True, print_background=True)
        browser.close()

    with fitz.open(stream=pdf, filetype="pdf") as doc:
        if len(doc) != 1 or abs(doc[0].rect.height - height * .75) > 4:
            raise ValueError("Unexpected print size. Inspect the layout.")
        png = doc[0].get_pixmap(matrix=fitz.Matrix(2.5, 2.5)).tobytes("png")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    (out / "profile.pdf").write_bytes(pdf)
    (out / "profile.png").write_bytes(png)
    print("Inspect the exported title, graphs and final exercise in", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--chromium", help="Optional path to an existing Chromium executable")
    args = parser.parse_args()
    export(args.html, args.out, args.chromium)
