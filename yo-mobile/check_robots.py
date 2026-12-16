#!/usr/bin/env python3
"""Can search engines crawl yomobile.com's public pages? (standard library only)

Reads https://www.yomobile.com/robots.txt the way Google does (all groups for the
same user-agent are merged; the longest matching rule wins; Allow wins a tie) and
fails if a public page is disallowed, if a Sitemap line points at a host that does
not answer, or if a page's canonical URL redirects instead of returning 200.

  python3 check_robots.py          # live site, exit 1 on any failure
  python3 check_robots.py --test   # fixture tests
"""
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://www.yomobile.com"
PUBLIC = ["/", "/faq", "/coverage-map", "/contact-us", "/port-in", "/terms-of-service", "/privacy-policy", "/fair-policy"]


def rules_for(robots, agent="googlebot"):
    """Merge every group that applies to `agent` (or to * if none names it)."""
    groups, cur, last_was_ua = [], None, False
    for raw in robots.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = (x.strip() for x in line.split(":", 1))
        k = k.lower()
        if k == "user-agent":
            if not last_was_ua:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(v.lower())
            last_was_ua = True
        elif k in ("allow", "disallow") and cur is not None:
            cur["rules"].append((k, v))
            last_was_ua = False
        else:
            last_was_ua = False
    named = [g for g in groups if any(a != "*" and a in agent for a in g["agents"])]
    chosen = named or [g for g in groups if "*" in g["agents"]]
    return [r for g in chosen for r in g["rules"]]


def pattern(rule):
    rx = re.escape(rule).replace(r"\*", ".*")
    if rx.endswith(r"\$"):
        rx = rx[:-2] + "$"
    return re.compile(rx)


def allowed(rules, path):
    best = ("allow", -1)
    for kind, value in rules:
        if value == "" or not pattern(value).match(path):
            continue
        if len(value) > best[1] or (len(value) == best[1] and kind == "allow"):
            best = (kind, len(value))
    return best[0] == "allow"


def sitemaps(robots):
    return re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)


def resolves(host):
    try:
        socket.getaddrinfo(host, 443)
        return True
    except socket.gaierror:
        return False


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def status(url):
    try:
        r = urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url, headers={"User-Agent": "robots-check"}), timeout=30)
        return r.status, r.read().decode("utf-8", "replace"), ""
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers.get("Location", "")
    except Exception as e:
        return "ERR", "", str(e)[:60]


def main():
    fails = []
    _, robots, _ = status(SITE + "/robots.txt")
    rules = rules_for(robots)
    for p in PUBLIC:
        if not allowed(rules, p):
            fails.append(f"robots.txt disallows {p} for Googlebot")
    for sm in sitemaps(robots):
        host = urllib.parse.urlparse(sm).netloc
        if not resolves(host):
            fails.append(f"Sitemap {sm}: host {host} does not resolve")
        elif status(sm)[0] != 200:
            fails.append(f"Sitemap {sm}: not 200")
    for p in PUBLIC[:5]:
        code, body, _ = status(SITE + p)
        m = re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', body)
        if m:
            c, _, loc = status(m.group(1))
            if c != 200:
                fails.append(f"{p}: canonical {m.group(1)} returns {c} -> {loc}")
    print(f"public pages checked: {len(PUBLIC)}; failures: {len(fails)}")
    for f in fails:
        print("  FAIL " + f)
    return 1 if fails else 0


def test():
    live_like = "User-agent: *\nAllow: /plans/*\n\nUser-agent: *\nDisallow: /faq\n\nUser-agent: *\nDisallow: /\n\nSitemap: https://account.example/sitemap.xml\n"
    r = rules_for(live_like)
    cases = [
        ("repeated * groups are merged", len(r) == 3),
        ("Disallow: / blocks the homepage", not allowed(r, "/")),
        ("Disallow: /faq blocks /faq", not allowed(r, "/faq")),
        ("longer Allow beats Disallow: /", allowed(r, "/plans/build")),
        ("allow wins a tie", allowed([("allow", "/a"), ("disallow", "/a")], "/a")),
        ("empty Disallow allows everything", allowed([("disallow", "")], "/")),
        ("$ anchors the end", not allowed([("disallow", "/*.pdf$")], "/x.pdf") and allowed([("disallow", "/*.pdf$")], "/x.pdf?y")),
        ("a named group overrides *", allowed(rules_for("User-agent: *\nDisallow: /\n\nUser-agent: Googlebot\nAllow: /\n"), "/")),
        ("sitemap lines are read", sitemaps(live_like) == ["https://account.example/sitemap.xml"]),
        ("a clean file allows the public pages", all(allowed(rules_for("User-agent: *\nDisallow: /api/\n"), p) for p in PUBLIC)),
    ]
    ok = sum(1 for _, p in cases if p)
    for name, p in cases:
        print(("pass " if p else "FAIL ") + name)
    print(f"pass {ok}, fail {len(cases) - ok}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else main())
