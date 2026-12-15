"""Fail CI when a Breezy job's JobPosting.datePosted lags the board's published date."""
import json, re, sys, datetime, urllib.request

BOARD = "https://zact-inc.breezy.hr"
MAX_LAG_DAYS = 30

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "zact-jobs-check"})
    return urllib.request.urlopen(req, timeout=30).read().decode()

def job_posting(html):
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        data = json.loads(block)
        if data.get("@type") == "JobPosting":
            return data
    return None

def verdict(name, published, posting):
    if posting is None:
        return False, f"{name}: no JobPosting block"
    lag = (datetime.date.fromisoformat(published[:10]) - datetime.date.fromisoformat(posting["datePosted"][:10])).days
    if lag > MAX_LAG_DAYS:
        return False, f"{name}: datePosted {posting['datePosted'][:10]} is {lag} days older than board date {published[:10]}"
    return True, f"{name}: ok (lag {lag} d)"

def selftest():
    cases = [
        (("A", "2026-12-07T05:00:00Z", {"datePosted": "2026-12-07"}), True),
        (("B", "2026-12-07T05:00:00Z", {"datePosted": "2026-11-08"}), True),   # 29 days
        (("C", "2026-12-07T05:00:00Z", {"datePosted": "2026-10-09"}), False),  # 59 days
        (("D", "2026-12-07T05:00:00Z", None), False),
        (("E", "2026-11-18T00:00:00Z", {"datePosted": "2025-10-27"}), False),
    ]
    ok = sum(verdict(*args)[0] == want for args, want in cases)
    print(f"selftest: pass {ok}, fail {len(cases) - ok}")
    return ok == len(cases)

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    results = [verdict(j["name"], j["published_date"], job_posting(get(j["url"]))) for j in json.loads(get(BOARD + "/json"))]
    for _, line in results:
        print(line)
    passed = sum(ok for ok, _ in results)
    print(f"pass {passed}, fail {len(results) - passed}")
    sys.exit(0 if passed == len(results) else 1)
