#!/usr/bin/env python3
"""For every URL in skylarq.ai/sitemap.xml, read the HTML exactly as served (no
JavaScript, like GPTBot, ClaudeBot, PerplexityBot or a link preview) and fail if
the page has no visible words, no <h1>, or shows {{ template }} placeholders.

  python3 check_served_text.py          # live, exit 1 on any problem
  python3 check_served_text.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with Skylarq.
"""
import html, re, sys, urllib.parse, urllib.request

SITEMAP = "https://skylarq.ai/sitemap.xml"
UA = {"User-Agent": "Mozilla/5.0 (served-text-check)"}
MIN_WORDS = 40


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def served_text(page):
    body = page[page.find("<body"):] if "<body" in page else page
    body = re.sub(r"<(script|style|template)\b.*?</\1>", " ", body, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()


def problems(page):
    text = served_text(page)
    out = []
    words = len(text.split())
    if words < MIN_WORDS:
        out.append("%d visible words" % words)
    if not re.search(r"<h1[\s>]", page, re.I):
        out.append("no <h1>")
    ph = sorted(set(re.findall(r"\{\{[^}]*\}\}", text)))
    if ph:
        out.append("placeholders " + " ".join(ph[:3]))
    return out


def live():
    urls = re.findall(r"<loc>([^<]+)</loc>", get(SITEMAP))
    bad = 0
    for u in urls:
        p = problems(get(u))
        bad += bool(p)
        print(("FAIL " if p else "ok   ") + urllib.parse.unquote(u.replace("https://skylarq.ai", "") or "/") + ("  " + "; ".join(p) if p else ""))
    print("%d pages checked, %d with problems" % (len(urls), bad))
    return 1 if bad else 0


def test():
    words = " ".join(["word"] * 60)
    cases = [
        ("rendered page passes", problems("<html><body><h1>Title</h1><p>%s</p></body></html>" % words) == []),
        ("empty x-dc shell fails on words and h1",
         problems('<body><x-dc><dc-import name="SolutionPage" data="{{ data }}"></dc-import></x-dc>'
                  '<script type="text/x-dc">class C { renderVals(){ return {data:{h1pre:"Law firms"}} } }</script></body>')
         == ["0 visible words", "no <h1>"]),
        ("placeholder in visible text fails",
         any(p.startswith("placeholders {{ s.body }}") for p in problems("<body><h1>T</h1><p>{{ s.body }} %s</p></body>" % words))),
        ("placeholder only inside an attribute is not visible text",
         problems('<body><h1>T</h1><div data="{{ data }}">%s</div></body>' % words) == []),
        ("script text is not counted as words", served_text("<body><script>var a = 'lots of words here';</script></body>") == ""),
        ("entities are decoded", served_text("<body>Terms &amp; privacy</body>") == "Terms & privacy"),
        ("h1 with attributes counts", "no <h1>" not in problems('<body><h1 class="x">T</h1>%s</body>' % words)),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
