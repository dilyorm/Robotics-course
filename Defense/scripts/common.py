"""Shared page style and helpers for the explanation PDFs (HTML -> PDF with headless Chromium).

The figures come from the executed notebooks, so the PDFs always show the same plots as the notebooks.
"""
import base64
import html
import io
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import nbformat

REPO = Path(__file__).resolve().parents[2]
LAB12 = REPO / "12_Kalman_filtering" / "Lab12"
LAB13 = REPO / "13_Move-to-pose+Obstacle_avoidance" / "Lab13"
LAB14 = REPO / "14_Pure_pursuit_control" / "Lab14"

C = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17']
INK, MUTED = '#191919', '#666666'

CSS = r"""
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: 'Inter', 'Segoe UI', 'DejaVu Sans', sans-serif; color: #191919; font-size: 9.6pt; line-height: 1.42;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { width: 297mm; height: 210mm; padding: 11mm 14mm 9mm 14mm; position: relative; overflow: hidden;
        page-break-after: always; display: flex; flex-direction: column; }
.page:last-child { page-break-after: auto; }
.ph { display: flex; align-items: baseline; gap: 9px; margin-bottom: 7px; }
.ph .num { background: #191919; color: #fff; font-weight: 700; font-size: 11pt; padding: 1px 7px; border-radius: 4px; }
.ph h2 { font-size: 17pt; margin: 0; font-weight: 750; letter-spacing: -0.2px; }
.ph .tag { margin-left: auto; color: #666; font-size: 9.5pt; }
.foot { position: absolute; left: 14mm; right: 14mm; bottom: 5mm; display: flex; justify-content: space-between;
        color: #9a9a9a; font-size: 7.5pt; }
.eyebrow { font-size: 9pt; letter-spacing: 1.6px; color: #666; font-weight: 600; text-transform: uppercase; }
h1 { font-size: 26pt; margin: 2px 0 4px 0; letter-spacing: -0.5px; font-weight: 800; }
.lead { font-size: 11pt; color: #444; margin: 0 0 10px 0; max-width: 250mm; }
h3 { font-size: 10.5pt; margin: 8px 0 4px 0; font-weight: 700; }
h4 { font-size: 9.6pt; margin: 6px 0 3px 0; font-weight: 700; }
p { margin: 0 0 5px 0; }
ul, ol { margin: 2px 0 5px 0; padding-left: 16px; }
li { margin-bottom: 2px; }
code, .mono { font-family: 'JetBrains Mono', 'Consolas', 'DejaVu Sans Mono', monospace; font-size: 8.4pt; background: #f1f3f6;
              padding: 0 3px; border-radius: 3px; }
pre.code { font-family: 'JetBrains Mono', 'Consolas', monospace; font-size: 7.6pt; line-height: 1.38; background: #0f1724;
           color: #e6edf3; border-radius: 7px; padding: 8px 11px; margin: 0 0 6px 0; white-space: pre-wrap;
           overflow-wrap: anywhere; overflow: hidden; }
pre.code.xs { font-size: 6.7pt; line-height: 1.3; padding: 6px 9px; }
.tile .v.m { font-size: 15pt; }
sub { font-size: 72%; vertical-align: -0.25em; line-height: 0; }
pre.code .c { color: #7d8da1; }
.grid { display: grid; gap: 10px; }
.g2 { grid-template-columns: 1fr 1fr; }
.g3 { grid-template-columns: 1fr 1fr 1fr; }
.g4 { grid-template-columns: repeat(4, 1fr); }
.g12 { grid-template-columns: 1fr 2fr; }
.g21 { grid-template-columns: 2fr 1fr; }
.g32 { grid-template-columns: 3fr 2fr; }
.g23 { grid-template-columns: 2fr 3fr; }
.card { border: 1px solid #e3e6ea; border-radius: 8px; padding: 8px 10px; background: #fff; }
.note { border-radius: 8px; padding: 8px 11px; margin-bottom: 7px; }
.note h4 { margin-top: 0; }
.blue { background: #eaf3fd; border: 1px solid #c9dff8; }
.yellow { background: #fff6dc; border: 1px solid #f3dd9b; }
.green { background: #e6f8f2; border: 1px solid #b6eadb; }
.orange { background: #fff0e6; border: 1px solid #fbd2b5; }
.pink { background: #fdeef5; border: 1px solid #f6cbe0; }
.gray { background: #f5f6f8; border: 1px solid #e3e6ea; }
.formula { background: #f7f8fa; border: 1px solid #e3e6ea; border-radius: 8px; padding: 7px 12px; margin: 0 0 7px 0;
           font-family: 'DejaVu Serif', 'Cambria Math', 'Cambria', serif; font-size: 10.5pt; text-align: center; line-height: 1.6; }
.formula.left { text-align: left; }
.formula .lbl { font-family: 'Inter', 'Segoe UI', sans-serif; font-size: 8pt; color: #666; display: block; text-align: left; }
table.t { border-collapse: collapse; width: 100%; font-size: 8.4pt; margin-bottom: 6px; }
table.t th { text-align: left; font-size: 7.3pt; text-transform: uppercase; letter-spacing: 0.5px; color: #555;
             border-bottom: 1.5px solid #191919; padding: 3px 5px; font-weight: 650; }
table.t td { border-bottom: 1px solid #e6e8eb; padding: 3px 5px; vertical-align: top; }
table.t td.r, table.t th.r { text-align: right; font-variant-numeric: tabular-nums; }
table.t tr.hl td { background: #fff6dc; }
.steps { display: flex; align-items: stretch; gap: 6px; margin: 4px 0 10px 0; }
.step { flex: 1; text-align: center; }
.step .box { border: 1px solid #e3e6ea; border-radius: 8px; padding: 9px 4px; height: 66px; display: flex;
             flex-direction: column; justify-content: center; }
.step .box b { font-size: 15pt; display: block; }
.step .box span { font-size: 7.6pt; color: #555; }
.step.dark .box { background: #191919; color: #fff; border-color: #191919; }
.step.dark .box span { color: #f2a600; }
.step .cap { font-size: 7.8pt; margin-top: 3px; font-weight: 650; }
.step .sub { font-size: 7pt; color: #777; }
.arrow { align-self: center; color: #aaa; font-size: 12pt; margin-top: -18px; }
.tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.tile { border: 1px solid #e3e6ea; border-radius: 8px; padding: 7px 10px; }
.tile .k { font-size: 7.8pt; color: #666; }
.tile .v { font-size: 20pt; font-weight: 800; letter-spacing: -0.5px; line-height: 1.15; }
.tile .s { font-size: 7.6pt; color: #666; }
img.fig { width: 100%; display: block; border-radius: 4px; }
.cap { font-size: 7.8pt; color: #666; margin-top: 2px; }
.qa { border-left: 3px solid #257de0; padding: 2px 0 2px 9px; margin-bottom: 7px; }
.qa .q { font-weight: 700; font-size: 9.8pt; margin-bottom: 2px; }
.qa.o { border-left-color: #f47230; } .qa.g { border-left-color: #00b894; } .qa.y { border-left-color: #f2a600; }
.qa.p { border-left-color: #ee7fac; }
.pill { display: inline-block; font-size: 7pt; font-weight: 700; padding: 0 6px; border-radius: 9px; background: #191919;
        color: #fff; vertical-align: middle; margin-right: 4px; }
.small { font-size: 8.2pt; }
.muted { color: #666; }
.mat { display: inline-block; vertical-align: middle; border-left: 1.5px solid #191919; border-right: 1.5px solid #191919;
       border-radius: 4px; padding: 0 5px; margin: 0 3px; }
.mat table { border-collapse: collapse; }
.mat td { padding: 0 6px; text-align: center; font-family: 'DejaVu Serif', 'Cambria Math', 'Cambria', serif; font-size: 9.6pt; }
.col { display: flex; flex-direction: column; }
.fill { flex: 1; }
"""


def esc(s):
    return html.escape(s, quote=False)


def code(src, comment_marker='--'):
    """Dark code pane; comments (from comment_marker or #) greyed."""
    out = []
    for line in src.strip('\n').split('\n'):
        e = esc(line)
        for mk in (comment_marker, '#'):
            j = line.find(mk)
            if j >= 0 and (mk != '#' or comment_marker == '#'):
                e = esc(line[:j]) + '<span class="c">' + esc(line[j:]) + '</span>'
                break
        out.append(e)
    return '<pre class="code">' + '\n'.join(out) + '</pre>'


def mat(rows):
    return '<span class="mat"><table>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table></span>'


def table(head, rows, right=(), hl=()):
    h = ''.join(f'<th class="r">{x}</th>' if i in right else f'<th>{x}</th>' for i, x in enumerate(head))
    body = []
    for k, r in enumerate(rows):
        tds = ''.join(f'<td class="r">{x}</td>' if i in right else f'<td>{x}</td>' for i, x in enumerate(r))
        body.append(f'<tr class="hl">{tds}</tr>' if k in hl else f'<tr>{tds}</tr>')
    return f'<table class="t"><thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def page(num, title, tag, body, foot, pno):
    hdr = (f'<div class="ph"><span class="num">{num}</span><h2>{title}</h2><span class="tag">{tag}</span></div>'
           if num is not None else '')
    return f'<section class="page">{hdr}{body}<div class="foot"><span>{foot}</span><span>{pno}</span></div></section>'


def nb_figures(nb_path, marker):
    """PNG outputs (data URIs) of the first code cell whose source contains marker."""
    nb = nbformat.read(nb_path, 4)
    for c in nb.cells:
        if c.cell_type == 'code' and marker in c.source:
            return ['data:image/png;base64,' + o.data['image/png'].replace('\n', '')
                    for o in c.get('outputs', []) if o.output_type == 'display_data' and 'image/png' in o.data]
    raise KeyError(marker)


def png(fig, dpi=200):
    import matplotlib.pyplot as plt
    b = io.BytesIO(); fig.savefig(b, format='png', dpi=dpi, bbox_inches='tight'); plt.close(fig)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def img(uri, style=''):
    return f'<img class="fig" src="{uri}" style="{style}">'


RENDER_JS = r"""
const [playwright, src, out] = process.argv.slice(2);
const { chromium } = require(playwright);   // full path from find_playwright()
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + src, { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.ready);
  const over = await p.evaluate(() => [...document.querySelectorAll('.page')].map((e, i) => {
    let worst = 0;
    const bottom = e.getBoundingClientRect().bottom - 8 * 96 / 25.4;   // above the footer line
    for (const c of e.querySelectorAll('*')) {
      if (c.closest('.foot')) continue;
      const r = c.getBoundingClientRect();
      if (r.height > 0) worst = Math.max(worst, r.bottom - bottom);
    }
    return [i + 1, Math.round(worst)];
  }).filter(x => x[1] > 0));
  if (over.length) console.log('OVERFLOW (page, px):', JSON.stringify(over));
  await p.pdf({ path: out, width: '297mm', height: '210mm', printBackground: true, preferCSSPageSize: true });
  await b.close();
})();
"""


SUB = re.compile(r'(?<![A-Za-z0-9_])(k|K|τ|λ|θ|L|ω|T|v|x|y|κ|ν)_(ρ|α|β|g|in|out|i|d|n|m|R,L|r|wheel|seg|max|la|l|0|ref)(?![A-Za-z0-9_])')


def subscripts(doc):
    # k_ρ -> k<sub>ρ</sub> outside <pre>, <code> and attribute values
    parts = re.split(r'(<pre.*?</pre>|<code>.*?</code>|<[^>]+>)', doc, flags=re.S)
    return ''.join(x if x.startswith('<') else SUB.sub(r'\1<sub>\2</sub>', x) for x in parts)


OVERFLOW_JS = r"""
<script>addEventListener('load', () => document.fonts.ready.then(() => {
  const over = [...document.querySelectorAll('.page')].map((e, i) => {
    const bottom = e.getBoundingClientRect().bottom - 8 * 96 / 25.4; let worst = 0;
    for (const c of e.querySelectorAll('*')) {
      if (c.closest('.foot')) continue;
      const r = c.getBoundingClientRect();
      if (r.height > 0) worst = Math.max(worst, r.bottom - bottom);
    }
    return [i + 1, Math.round(worst)];
  });
  document.body.setAttribute('data-over', JSON.stringify(over));
}));</script>
"""


FIT_JS = r"""
<script>/* enlarge the content of every page until it fills the page (text reflows, nothing is cut) */
addEventListener('load', () => document.querySelectorAll('.page').forEach(p => {
  const box = document.createElement('div'); box.style.width = '100%';
  [...p.children].forEach(c => { if (!c.classList.contains('foot')) box.appendChild(c); });
  p.prepend(box);
  const limit = p.getBoundingClientRect().bottom - 13 * 96 / 25.4;
  let lo = 0.8, hi = FITMAX;
  for (let i = 0; i < 9; i++) { const z = (lo + hi) / 2; box.style.zoom = z; if (box.getBoundingClientRect().bottom <= limit) lo = z; else hi = z; }
  box.style.zoom = lo;
}));</script>
"""


def find_chrome():
    cands = [shutil.which(n) for n in ('google-chrome', 'chromium', 'chrome', 'msedge')]
    cands += [r'C:\Program Files\Google\Chrome\Application\chrome.exe',
              r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe']
    return next((c for c in cands if c and Path(c).exists()), None)


def find_playwright():
    """Playwright installed in this repository, or None. Never searched next to the HTML file or in a temp folder."""
    cands = [d / 'node_modules' / 'playwright' for d in (REPO / 'Defense' / 'scripts', REPO / 'Defense', REPO)]
    return next((c for c in cands if c.is_dir()), None) if shutil.which('node') else None


def render_chrome(src, out_pdf):
    """PDF with an installed Chrome/Edge when Playwright is missing. The last number per page: px over (+) or free (-)."""
    exe = find_chrome()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        base = [exe, '--headless=new', '--disable-gpu', f'--user-data-dir={prof}', '--virtual-time-budget=8000']
        r = subprocess.run(base + ['--window-size=1400,1000', '--dump-dom', src.as_uri()], capture_output=True, text=True, encoding='utf-8')
        over = json.loads(html.unescape(re.search(r'data-over="([^"]*)"', r.stdout).group(1)))
        bad = [x for x in over if x[1] > 0]
        print('OVERFLOW (page, px): ' + json.dumps(bad) if bad else 'no overflow')
        subprocess.run(base + ['--no-pdf-header-footer', f'--print-to-pdf={Path(out_pdf).resolve()}', src.as_uri()], capture_output=True, check=True)


def render(pages, title, out_pdf, html_copy=None, extra_css='', fit=0):
    pages = [subscripts(pg) for pg in pages]
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{esc(title)}</title><style>{CSS}{extra_css}</style></head>'
           f'<body>{"".join(pages)}{FIT_JS.replace("FITMAX", str(fit)) if fit else ""}{OVERFLOW_JS}</body></html>')
    # private folder, new for every run: nobody else can put files there
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as private:
        src = (Path(html_copy) if html_copy else Path(private) / (Path(out_pdf).stem + '.html')).resolve()
        src.write_text(doc, encoding='utf-8')
        playwright = find_playwright()
        if playwright:
            js = Path(private) / 'render.js'; js.write_text(RENDER_JS, encoding='utf-8')
            r = subprocess.run([shutil.which('node'), str(js), str(playwright), str(src), str(out_pdf)], capture_output=True, text=True)
            print(r.stdout.strip() or 'no overflow', r.stderr.strip()[-2000:])
        elif find_chrome():
            render_chrome(src, out_pdf)
        else:
            raise SystemExit('No PDF made: install Chrome or Edge, or Playwright in the repository folder')
    print('wrote', out_pdf)
