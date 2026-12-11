#!/usr/bin/env python3
"""check_hiring_links.py [--patched]: does every "We are Hiring" link in the ever-co org reach the open positions?
Needs the GitHub CLI (gh) for READMEs and code search; follows links with plain HTTP."""
import base64, json, re, subprocess, sys, urllib.request
PATCHED = "--patched" in sys.argv  # apply fix.py's two rewrites in memory, then check
def fix(text, repo):
    text = text.replace("https://github.com/ever-co/jobs#available-positions", "https://github.com/ever-co/hiring#available-positions")
    if repo == "ever-co/hiring":
        text = re.sub(r"https://github\.com/ever-co/jobs/blob/master/(\w+\.md)", r"https://github.com/ever-co/hiring/blob/master/\1", text)
    return text
def gh(*a): return json.loads(subprocess.run(["gh", "api", *a], capture_output=True, text=True).stdout or "null")
def readme(repo):
    d = gh(f"repos/{repo}/readme"); t = base64.b64decode(d["content"]).decode() if d and "content" in d else ""
    return fix(t, repo) if PATCHED else t
def http(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "link-check"}), timeout=20)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
passed = failed = 0
def result(ok, label):
    global passed, failed
    passed += ok; failed += (not ok); print(("pass " if ok else "FAIL ") + label)
# 1) the three role links in the hiring README must open the role description
for url in re.findall(r"\((https://github\.com/ever-co/[^)]+\.md)\)", readme("ever-co/hiring")):
    st, body = http(url); result(st == 200 and "How to apply" in body, f"hiring/README -> {url} ({st})")
# 2) every org README's "We are Hiring" link must land on a README with an "Available Positions" heading
hits = gh("-X", "GET", "search/code", "-f", 'q=org:ever-co "#available-positions"', "-f", "per_page=100")
for repo in sorted({i["repository"]["full_name"] for i in (hits or {}).get("items", [])}):
    for url in sorted(set(re.findall(r"https://github\.com/(ever-co/[\w.-]+)#available-positions", readme(repo)))):
        target = readme(url); ok = bool(re.search(r"^#+\s*available positions", target, re.I | re.M))
        result(ok, f"{repo} -> github.com/{url}#available-positions" + ("" if ok else " (no such heading there)"))
print(f"pass {passed}  fail {failed}")
