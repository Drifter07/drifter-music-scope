"""Validate offline print layout and write one PDF page per essay chapter."""
import argparse
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright


def export(source, output, chromium=None):
    if output.exists() or output.suffix.lower() != '.pdf':
        raise ValueError('Supply an unused PDF filename.')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium)
        page = browser.new_page(offline=True, viewport={'width':1024,'height':1400})
        errors = []
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.emulate_media(media='print')
        page.goto(source.resolve().as_uri())
        page.evaluate('document.fonts.ready')
        page.evaluate('Promise.all([...document.images].map(i=>i.decode()))')
        chapters = page.locator('main > section.page')
        count = chapters.count()
        if not count or errors or not page.evaluate('window.reportReady===true'):
            raise ValueError('Use a complete, locally generated listening essay.')
        overflow = chapters.evaluate_all("""pages=>pages.map((p,i)=>{
            const box=p.getBoundingClientRect(), bottom=p.querySelector('footer').getBoundingClientRect().bottom
            return bottom>box.bottom-20||p.scrollWidth>p.clientWidth?i+1:null
        }).filter(Boolean)""")
        if overflow:
            raise ValueError('Shorten or split overflowing chapters before printing: '+str(overflow))
        pdf = page.pdf(print_background=True,prefer_css_page_size=True,outline=True,tagged=True)
        browser.close()
    with fitz.open(stream=pdf,filetype='pdf') as f:
        if len(f)!=count or any('DRIFTER' not in p.get_text() or '\ufffd' in p.get_text() for p in f):
            raise ValueError('Check page breaks and CJK fonts before delivering.')
    output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with output.open('xb') as out:
        out.write(pdf)
    print(count,'chapters. Review the rendered pages, diagrams and labels:',output)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--chromium')
    args=cli.parse_args()
    export(args.source,args.output,args.chromium)
