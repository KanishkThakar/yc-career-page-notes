#!/usr/bin/env python3
"""Check that each gaya.ai/careers/<slug>/ JobPosting says the same thing about
where applicants can live as the Dover posting it links to.

  python3 check_jobposting.py          # live check, exit 1 on any mismatch
  python3 check_jobposting.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with Gaya.
"""
import json, re, sys, urllib.request

BOARD = "gayafi"
UA = {"User-Agent": "Mozilla/5.0 (jobposting-check)"}


def get(url, as_json=False):
    body = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
    return json.loads(body) if as_json else body.decode("utf-8", "replace")


def slugify(title):
    t = title.lower().replace("&", " ")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def dover_rule(locations):
    """Dover locations -> the set of countries an applicant may live in.
    'International' (a Dover REGION) means outside-US remote is allowed: None = not US-only."""
    names = [l["name"] for l in locations]
    if any(n == "International" for n in names):
        return None
    countries = set()
    for n in names:
        countries.add("USA" if n.endswith(", USA") or n == "United States" else n.split(", ")[-1])
    return countries


def jsonld_rule(job):
    req = job.get("applicantLocationRequirements")
    if not req:
        return None
    req = req if isinstance(req, list) else [req]
    return {r.get("name") for r in req}


def jobposting(html):
    for block in re.findall(r'application/ld\+json">(.*?)</script>', html, re.S):
        d = json.loads(block)
        if d.get("@type") == "JobPosting":
            return d
    return None


def compare(site_job, dover_locations):
    """Return a list of problems (empty = consistent)."""
    problems = []
    want, have = dover_rule(dover_locations), jsonld_rule(site_job)
    if want != have:
        problems.append("applicantLocationRequirements %s, Dover says %s"
                        % (sorted(have) if have else "none", "International" if want is None else sorted(want)))
    if site_job.get("description", "").lstrip().startswith("#"):
        problems.append("description is raw Markdown, not HTML")
    return problems


def live():
    page = get("https://app.dover.com/api/v1/careers-page-slug/%s" % BOARD, True)
    jobs = get("https://app.dover.com/api/v1/careers-page/%s/jobs" % page["id"], True)["results"]
    seen, bad, n = set(), 0, 0
    for j in jobs:
        slug = slugify(j["title"])
        if slug in seen:
            continue
        seen.add(slug)
        try:
            html = get("https://gaya.ai/careers/%s/" % slug)
        except Exception as e:  # role on Dover but no page on gaya.ai
            print("SKIP %-45s no careers page (%s)" % (slug, e))
            continue
        job = jobposting(html)
        if not job:
            print("SKIP %-45s no JobPosting" % slug)
            continue
        n += 1
        p = compare(job, j.get("locations") or [])
        bad += bool(p)
        print(("FAIL " if p else "ok   ") + "%-45s %s" % (slug, "; ".join(p)))
    print("%d pages checked, %d with problems" % (n, bad))
    return 1 if bad else 0


def test():
    usa = {"applicantLocationRequirements": {"@type": "Country", "name": "USA"}, "description": "<p>x</p>"}
    intl = [{"name": "International"}]
    states = [{"name": "Ohio, USA"}, {"name": "Utah, USA"}]
    cases = [
        ("US-only page, Dover International -> flagged", compare(usa, intl) != []),
        ("US-only page, Dover US states -> clean", compare(usa, states) == []),
        ("no requirement, Dover International -> clean", compare({"description": "<p>x</p>"}, intl) == []),
        ("Markdown description -> flagged", any("Markdown" in p for p in compare({"description": "## Role"}, intl))),
        ("list of countries is read", jsonld_rule({"applicantLocationRequirements": [{"name": "USA"}, {"name": "India"}]}) == {"USA", "India"}),
        ("slug: AI Software Engineer", slugify("AI Software Engineer") == "ai-software-engineer"),
        ("slug: Product Manager - Onboarding & Product Analytics",
         slugify("Product Manager - Onboarding & Product Analytics") == "product-manager-onboarding-product-analytics"),
        ("JobPosting found among other JSON-LD blocks",
         jobposting('<script type="application/ld+json">{"@type":"Organization"}</script>'
                    '<script type="application/ld+json">{"@type":"JobPosting","title":"T"}</script>')["title"] == "T"),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
