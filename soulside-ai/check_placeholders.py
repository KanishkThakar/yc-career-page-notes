#!/usr/bin/env python3
"""Fail the build if the live sitemap lists placeholder or utility pages.

usage: python3 check_placeholders.py [https://www.soulside.ai] | --selftest
"""
import re, sys, urllib.request, xml.etree.ElementTree as ET

LOREM = re.compile(r"\blorem ipsum\b|\bdolor sit amet\b|\bconsectetur adipiscing\b", re.I)
UTILITY = re.compile(r"/(thank-you|thanks|confirmation)(/|$)", re.I)
UA = {"User-Agent": "Mozilla/5.0 placeholder-check"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def head_bits(html):
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    robots = re.search(r'<meta[^>]+name=["\']robots["\'][^>]*>', html, re.I)
    og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)|<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']', html, re.I)
    return (title.group(1).strip() if title else "",
            robots.group(0) if robots else "",
            (og.group(1) or og.group(2)) if og else "")

def verdict(url, html):
    """Return a list of problems for one sitemap URL (empty list = pass)."""
    problems = []
    title, robots, og = head_bits(html)
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    if LOREM.search(title):
        problems.append(f"placeholder title: {title!r}")
    elif LOREM.search(text):
        problems.append("placeholder text in page body")
    if "placeholder" in og.lower():
        problems.append(f"placeholder og:image: {og.rsplit('/', 1)[-1]}")
    if UTILITY.search(url) and "noindex" not in robots.lower():
        problems.append("form thank-you page is in the sitemap and indexable")
    return problems

def sitemap(origin):
    root = ET.fromstring(get(origin.rstrip("/") + "/sitemap.xml"))
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    return [l.text.strip() for l in root.iter(ns + "loc")]

def selftest():
    cases = [
        ("https://x/resource/a", "<title>How Lorem Ipsum Health Reduced Dolor Sit Amet by 42%</title>", 1),
        ("https://x/resource/b", "<title>Real post</title><p>Lorem ipsum dolor sit amet</p>", 1),
        ("https://x/resource/c", '<title>Real post</title><meta property="og:image" content="https://cdn/x_ss-placeholder_l.jpg">', 1),
        ("https://x/thank-you/contact-form", "<title>Thank you!</title>", 1),
        ("https://x/thank-you/contact-form", '<title>Thank you!</title><meta name="robots" content="noindex">', 0),
        ("https://x/templates", "<title>Behavioral Health Documentation Templates</title><p>SIRP progress notes</p>", 0),
    ]
    ok = sum((len(verdict(u, h)) == n) for u, h, n in cases)
    print(f"selftest: pass {ok}, fail {len(cases) - ok}")
    return ok == len(cases)

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    origin = sys.argv[1] if len(sys.argv) > 1 else "https://www.soulside.ai"
    urls = sitemap(origin); bad = 0
    for u in urls:
        for p in verdict(u, get(u)):
            print(f"FAIL {u}: {p}"); bad += 1
    print(f"checked {len(urls)} sitemap URLs: problems {bad}")
    sys.exit(1 if bad else 0)
