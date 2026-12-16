"""Every link an Interview Engineer applicant can click must reach the IVE page or a live opening."""
import json, re, sys, time, html, urllib.request, urllib.error

UA = {"User-Agent": "Mozilla/5.0 (Macintosh) ive-link-check"}
BOARD = "https://boards-api.greenhouse.io/v1/boards/interviewengineering/jobs"
IVE_PAGE = "https://karat.com/become-an-interview-engineer/"
FOR_INTERVIEWEES = ("https://karat.com/candidate-experience/",)

def final_url(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)
        return r.geturl(), r.status
    except urllib.error.HTTPError as e:
        return url, e.code

def judge(kind, url, final, status, live_ids):
    """Return a problem string, or None if the link is fine."""
    if status != 200:
        return "%s returns %s" % (url, status)
    if kind == "post-link" and final.startswith(FOR_INTERVIEWEES):
        return "%s lands on %s, the page for people being interviewed" % (url, final)
    m = re.search(r"/interviewengineering/jobs/(\d+)", url)
    if m and int(m.group(1)) not in live_ids:
        return "%s points at job %s, which is closed (now %s)" % (url, m.group(1), final)
    return None

def live():
    jobs = json.load(urllib.request.urlopen(urllib.request.Request(BOARD + "?content=true", headers=UA), timeout=30))["jobs"]
    live_ids = {j["id"] for j in jobs}
    checks = []
    for j in jobs:
        for u in sorted(set(re.findall(r'href="(https://karat\.com/[^"]+)"', html.unescape(j["content"])))):
            checks.append(("post-link", u, j["title"]))
    page = urllib.request.urlopen(urllib.request.Request(IVE_PAGE, headers=UA), timeout=30).read().decode("utf-8", "replace")
    for u in sorted(set(re.findall(r'href="(https://[a-z-]*\.?greenhouse\.io/[^"]+)"', page))):
        checks.append(("ive-page-button", u, "become-an-interview-engineer"))
    cache, fails = {}, 0
    for kind, u, where in checks:
        if u not in cache:
            cache[u] = final_url(u); time.sleep(10 if "karat.com" in u else 1)  # karat.com robots.txt: Crawl-delay 10
        f, s = cache[u]
        p = judge(kind, u, f, s, live_ids)
        if p:
            fails += 1
            if fails <= 4: print("FAIL", where, "·", p)
    print("pass %d, fail %d (of %d links: %d job posts + the IVE page)" % (len(checks) - fails, fails, len(checks), len(jobs)))
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(live())
