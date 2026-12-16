#!/usr/bin/env python3
"""Check that every API URL a site advertises to agents is allowed by its own robots.txt.

Reads /.well-known/api-catalog (RFC 9727), /.well-known/ard.json and /openapi.json,
collects the URLs they point agents at, and evaluates each one against robots.txt
for a list of user agents, using RFC 9309 rules (groups with the same user agent
are merged; the longest matching rule wins; Allow wins a tie).

Usage:  python3 check_agent_paths.py https://www.fundcount.com     (exit 1 if any conflict)
        python3 check_agent_paths.py --test
Standard library only. Independent sample by Kanishk Thakar, not affiliated with FundCount.
"""
import json, re, sys, urllib.parse, urllib.request

AGENTS = ["*", "ClaudeBot", "Googlebot", "Bingbot", "GPTBot", "PerplexityBot", "CCBot"]


def parse_robots(text):
    """Return {agent_lower: [(allow_bool, pattern), ...]} with same-agent groups merged."""
    groups, agents, rules_started = {}, [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = [p.strip() for p in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if rules_started:
                agents, rules_started = [], False
            agents.append(val.lower())
            groups.setdefault(val.lower(), [])
        elif key in ("allow", "disallow"):
            rules_started = True
            for a in agents:
                groups.setdefault(a, []).append((key == "allow", val))
        else:
            rules_started = True if agents else rules_started
    return groups


def _match_len(pattern, path):
    if pattern == "":
        return -1
    rx = "^" + re.escape(pattern).replace(r"\*", ".*")
    if rx.endswith(r"\$"):
        rx = rx[:-2] + "$"
    m = re.match(rx, path)
    return len(pattern) if m else -1


def allowed(groups, agent, path):
    rules = groups.get(agent.lower())
    if rules is None:
        rules = groups.get("*", [])
    best, verdict = -1, True
    for is_allow, pat in rules:
        n = _match_len(pat, path)
        if n > best or (n == best and n >= 0 and is_allow):
            best, verdict = n, is_allow
    return verdict


def advertised_urls(catalog, ard, openapi):
    urls = []
    for entry in (catalog or {}).get("linkset", []):
        for item in entry.get("item", []):
            urls.append(item["href"])
    for e in (ard or {}).get("entries", []):
        urls.append(e["url"])
    base = [s["url"] for s in (openapi or {}).get("servers", [])]
    for b in base:
        for p in (openapi or {}).get("paths", {}):
            urls.append(b.rstrip("/") + p.split("{")[0].rstrip("/"))
    return list(dict.fromkeys(urls))


def conflicts(robots_text, urls, agents=AGENTS):
    g = parse_robots(robots_text)
    out = []
    for u in urls:
        path = urllib.parse.urlsplit(u).path or "/"
        for a in agents:
            if not allowed(g, a, path):
                out.append((a, path))
    return out


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "agent-path-check/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def run(site):
    site = site.rstrip("/")
    robots = fetch(site + "/robots.txt")
    get = lambda p: json.loads(fetch(site + p))
    urls = advertised_urls(get("/.well-known/api-catalog"), get("/.well-known/ard.json"), get("/openapi.json"))
    bad = conflicts(robots, urls)
    print("advertised agent URLs:", len(urls))
    for a, p in bad:
        print("BLOCKED  %-14s %s" % (a, p))
    print("conflicts:", len(bad))
    return 1 if bad else 0


FIX = """Allow: /wp-json/$
Allow: /wp-json/wp/v2/posts
Allow: /wp-json/wp/v2/pages
Allow: /wp-json/wp/v2/search
Disallow: /wp-json/
"""


def selftest():
    live_like = """User-agent: *
Disallow: /wp-json/
Disallow: /?rest_route=

User-agent: GPTBot
Allow: /

User-agent: *
Content-Signal: ai-train=no, search=yes, ai-input=yes
Allow: /
"""
    fixed = live_like.replace("Disallow: /wp-json/\n", FIX)
    g = parse_robots(live_like)
    cases = [
        ("merged * groups keep the Disallow", not allowed(g, "*", "/wp-json/wp/v2/pages")),
        ("unnamed bot falls back to *", not allowed(g, "ClaudeBot", "/wp-json/")),
        ("named GPTBot group is used alone", allowed(g, "GPTBot", "/wp-json/wp/v2/posts")),
        ("ordinary pages stay allowed", allowed(g, "*", "/pricing/")),
        ("longest match wins over Allow: /", not allowed(g, "Bingbot", "/wp-json/wp/v2/search")),
        ("fixed file allows the documented routes", allowed(parse_robots(fixed), "*", "/wp-json/wp/v2/pages")),
        ("fixed file still blocks the rest of /wp-json/", not allowed(parse_robots(fixed), "*", "/wp-json/wp/v2/users")),
        ("advertised URLs read from all three files", len(advertised_urls(
            {"linkset": [{"item": [{"href": "https://x/wp-json/"}]}]},
            {"entries": [{"url": "https://x/openapi.json"}]},
            {"servers": [{"url": "https://x/wp-json"}], "paths": {"/wp/v2/pages/{id}": {}}})) == 3),
        ("conflicts empty after fix", conflicts(fixed, ["https://x/wp-json/", "https://x/wp-json/wp/v2/pages", "https://x/wp-json/wp/v2/search"]) == []),
    ]
    fails = 0
    for name, ok in cases:
        print(("pass  " if ok else "FAIL  ") + name)
        fails += not ok
    print("pass %d, fail %d" % (len(cases) - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(selftest())
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else "https://www.fundcount.com"))
