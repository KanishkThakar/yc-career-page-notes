#!/usr/bin/env python3
"""Check that every known AI crawler is kept off the paths you mean to keep from them.

usage: python3 check_robots_ai.py [https://collinear.ai] [/data-acquisition] | --selftest
Group selection follows RFC 9309: a crawler obeys the one group whose
user-agent line equals its product token (case-insensitive); only if there is
none does it fall back to "*". Within the group the longest matching rule wins,
and Allow wins a tie.
"""
import re, sys, urllib.request

# Product tokens the vendors document for AI training, AI search and AI agents.
AI_AGENTS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User",                         # OpenAI
    "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai",     # Anthropic
    "Google-Extended", "Google-CloudVertexBot",                         # Google
    "Applebot-Extended", "PerplexityBot", "Perplexity-User",
    "CCBot", "Bytespider", "Amazonbot", "Meta-ExternalAgent", "Meta-ExternalFetcher",
    "cohere-ai", "Diffbot", "MistralAI-User", "DuckAssistBot", "Cloudflare-AI-Search",
]

def parse(txt):
    groups, cur, last_was_ua = [], None, False
    for raw in txt.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line: continue
        k, v = [x.strip() for x in line.split(":", 1)]; k = k.lower()
        if k == "user-agent":
            if not last_was_ua: cur = {"agents": [], "rules": []}; groups.append(cur)
            cur["agents"].append(v.lower()); last_was_ua = True
        elif k in ("allow", "disallow") and cur is not None:
            cur["rules"].append((k, v)); last_was_ua = False
        else:
            last_was_ua = False
    return groups

def group_for(groups, agent):
    a = agent.lower()
    own = [g for g in groups if a in g["agents"]]
    if own: return [r for g in own for r in g["rules"]], agent
    star = [g for g in groups if "*" in g["agents"]]
    return [r for g in star for r in g["rules"]], "*"

def allowed(rules, path):
    best = ("allow", -1)
    for kind, pat in rules:
        if not pat: continue                       # "Disallow:" with no path allows all
        rx = "^" + re.escape(pat).replace(r"\*", ".*").replace(r"\$", "$")
        if re.match(rx, path):
            n = len(pat)
            if n > best[1] or (n == best[1] and kind == "allow"): best = (kind, n)
    return best[0] == "allow"

def verdict(txt, path, agents=AI_AGENTS):
    g = parse(txt); out = []
    for a in agents:
        rules, used = group_for(g, a)
        if allowed(rules, path): out.append(f"{a} may crawl {path} (falls back to group '{used}')")
    return out

def selftest():
    t = "User-agent: GPTBot\nDisallow: /x\n\nUser-agent: ClaudeBot\nUser-agent: Claude-User\nDisallow: /x\n\nUser-agent: *\nAllow: /\n"
    cases = [
        (verdict(t, "/x", ["GPTBot"]), 0),
        (verdict(t, "/x", ["ClaudeBot", "Claude-User"]), 0),            # stacked user-agent lines share a group
        (verdict(t, "/x", ["Claude-SearchBot"]), 1),                    # no own group -> '*' -> allowed
        (verdict(t, "/y", ["GPTBot"]), 1),
        (verdict("User-agent: A\nDisallow: /x\nAllow: /x/ok\n", "/x/ok", ["A"]), 1),  # longest match wins
    ]
    ok = sum(len(got) == want for got, want in cases)
    print(f"selftest: pass {ok}, fail {len(cases) - ok}")
    return ok == len(cases)

if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(0 if selftest() else 1)
    origin = (sys.argv[1] if len(sys.argv) > 1 else "https://collinear.ai").rstrip("/")
    path = sys.argv[2] if len(sys.argv) > 2 else "/data-acquisition"
    txt = urllib.request.urlopen(urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": "robots-check"}), timeout=30).read().decode()
    probs = verdict(txt, path)
    for p in probs: print("FAIL", p)
    print(f"checked {len(AI_AGENTS)} AI crawler tokens against {path}: blocked {len(AI_AGENTS) - len(probs)}, allowed {len(probs)}")
    sys.exit(1 if probs else 0)
