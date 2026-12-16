from check_canonical import check_page
W = "https://www.eplus.com/who-we-are/careers"
def page(c, og=None):
    return '<link rel="canonical" href="%s"><meta property="og:url" content="%s">' % (c, og or c)
cases = [
    ("today: apex canonical that 308s", check_page(W, page("https://eplus.com/who-we-are/careers"), 308), 2),
    ("fixed: www canonical, 200", check_page(W, page(W), 200), 0),
    ("og:url drifts from canonical", check_page(W, page(W, "https://eplus.com/who-we-are/careers"), 200), 1),
    ("missing canonical", check_page(W, "<title>x</title>", None), 1),
    ("same host but canonical 404s", check_page(W, page(W + "-old"), 404), 1),
]
p = f = 0
for name, problems, want in cases:
    ok = len(problems) == want
    p += ok; f += (not ok)
    print(("PASS" if ok else "FAIL"), name, problems)
print("pass %d, fail %d" % (p, f))
