#!/usr/bin/env python3
"""Fill index.html's data regions with the values the page's own JavaScript shows.

The page is built once (build/gen.py) and the price job only rewrites its JSON data block, so
everything the JavaScript draws from that data (dates, prices, trends, sales, Market and Crafting
rows, Daily flips) used to be blank or out of date in the raw HTML that link previews, search engines
and AI tools read. This opens the page in headless Chromium, lets the JavaScript render the default
market (US Normal, Alliance, with no saved settings), and copies the rendered contents of those
regions back into the original HTML. Scripts and everything else stay exactly as built, and in a
browser the JavaScript still re-renders for whatever market the visitor picks.

Usage: python3 tools/prerender.py   (needs: pip install playwright; python -m playwright install chromium)
If anything fails, index.html is left as it was.
"""
import functools, http.server, os, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "index.html")

# Regions the JavaScript fills from the price data. Containers first; their contents are copied
# whole. Each selector is copied only if the original and rendered page have the same number of
# matches, so a layout change can't misplace content.
SELECTORS = ["#patterns .patbody", "#patprof", "#patmore", 
    "#flips .flipsbody", ".mkrows", ".crrows", ".sellwhere", ".netline", ".dlist", ".dnote",
    "#mknote", "#crmodenote", "#pnote", "#nextpt", ".crhead",
    ".asof", ".mkt", ".facname", "time.updated", "#f-cheap", "#f-cheapname", "#f-all",
    "[data-net]", "[data-all]", "[data-bt]", "[data-alltotal]", "td[data-item]", "td[data-trend]",
]
ATTRS = [("tr[data-row]", "hidden"), (".crmore", "hidden"), ("#flipcopy", "hidden"),
         ("time.updated", "datetime"), ("#f-cheapimg", "src")]

MERGE_JS = r"""
async ([sels, attrs]) => {
  const raw = await (await fetch('index.html', {cache: 'no-store'})).text();
  const doc = new DOMParser().parseFromString(raw, 'text/html');
  const report = [];
  for (const sel of sels) {
    const a = document.querySelectorAll(sel), b = doc.querySelectorAll(sel);
    if (a.length !== b.length) { report.push(sel + ': skipped (' + a.length + ' vs ' + b.length + ')'); continue; }
    a.forEach((el, i) => { b[i].innerHTML = el.innerHTML; });
    report.push(sel + ': ' + a.length);
  }
  for (const [sel, attr] of attrs) {
    const a = document.querySelectorAll(sel), b = doc.querySelectorAll(sel);
    if (a.length !== b.length) continue;
    a.forEach((el, i) => { if (el.hasAttribute(attr)) b[i].setAttribute(attr, el.getAttribute(attr)); else b[i].removeAttribute(attr); });
  }
  doc.documentElement.setAttribute('data-prerendered', new Date().toISOString());
  return {html: '<!DOCTYPE html>\n' + doc.documentElement.outerHTML, report};
}
"""


def main():
    from playwright.sync_api import sync_playwright
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    errors = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
            pg = b.new_page(viewport={"width": 1440, "height": 900})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(url, wait_until="load", timeout=60000)
            pg.wait_for_function("document.querySelectorAll('.mkrows .mkrow').length > 0", timeout=30000)
            try:  # the pattern table loads its market's JSON file
                pg.wait_for_function("document.querySelector('#patterns .patbody[data-ready]')", timeout=15000)
            except Exception:
                print("prerender: pattern table not ready, left for the browser")
            pg.wait_for_timeout(1500)  # let the money colouring finish
            out = pg.evaluate(MERGE_JS, [SELECTORS, ATTRS])
            b.close()
    finally:
        srv.shutdown()
    if errors:
        print("page errors while rendering:", errors[:3], file=sys.stderr)
    html = out["html"]
    if 'id="prices"' not in html or len(html) < 100000:
        raise SystemExit("prerender produced an unexpected page; index.html left unchanged")
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(html)
    print("prerendered:", "; ".join(out["report"]))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # never block a price update on this step
        print("prerender failed, index.html unchanged:", e, file=sys.stderr)
