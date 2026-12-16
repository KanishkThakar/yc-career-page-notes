#!/usr/bin/env python3
"""Flag Zoho Recruit postings whose text says remote but whose Remote Job flag is off,
and postings whose page title will end in a bare " in " (no city).
Usage: python3 check_zoho_jobs.py https://datacolor.zohorecruit.com/jobs/careers   |   --test"""
import html, json, re, sys, urllib.request

def load(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 zoho-check"})
    t = urllib.request.urlopen(req, timeout=60).read().decode("utf8", "ignore")
    m = re.search(r'(\[\{&#34;(?:Salary|Remote_Job).*?\}\])', t, re.S)
    return json.loads(html.unescape(m.group(1)))

def says_remote(desc):
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", desc or "")))
    return bool(re.search(r"\bremote\b", text[:400], re.I))

def problems(jobs):
    out = []
    for j in jobs:
        t = j.get("Posting_Title", "?")
        if says_remote(j.get("Job_Description")) and not j.get("Remote_Job"):
            out.append((t, "text says remote, Remote Job flag is off"))
        if not j.get("Remote_Job") and not j.get("City"):
            out.append((t, 'page title ends in "in " (no City, not flagged remote)'))
    return out

def test():
    cases = [
        ([{"Posting_Title": "A", "Job_Description": "<p>This is remote role for India applicants.</p>", "Remote_Job": False, "City": None}], 2),
        ([{"Posting_Title": "B", "Job_Description": "<p>This is remote role.</p>", "Remote_Job": True, "City": None}], 0),
        ([{"Posting_Title": "C", "Job_Description": "<p>On-site in Dallas.</p>", "Remote_Job": False, "City": "Dallas"}], 0),
        ([{"Posting_Title": "D", "Job_Description": "<p>Office role.</p>", "Remote_Job": False, "City": None}], 1),
        ([{"Posting_Title": "E", "Job_Description": "<p>Remote for US applicants.</p>", "Remote_Job": False, "City": "Dallas"}], 1),
        ([{"Posting_Title": "F", "Job_Description": "<p>On-site role.</p>" + "x" * 500 + " remote", "Remote_Job": False, "City": "Mckinney"}], 0),
        ([], 0),
    ]
    p = f = 0
    for jobs, want in cases:
        got = len(problems(jobs))
        if got == want: p += 1
        else: f += 1; print("FAIL", jobs[0]["Posting_Title"] if jobs else "[]", got, want)
    print(f"pass {p}, fail {f}")
    return f == 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(0 if test() else 1)
    jobs = load(sys.argv[1])
    found = problems(jobs)
    for t, why in found: print("FAIL", t, "-", why)
    flagged = {t for t, _ in found}
    print(f"{len(jobs)} postings, {len(flagged)} with problems, {len(found)} problems")
    sys.exit(1 if found else 0)
