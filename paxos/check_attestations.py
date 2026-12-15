#!/usr/bin/env python3
"""Check every attestation link on paxos.com/transparency/<asset>.
For each month link: the PDF downloads, has a text layer, and the report
date inside it matches the year row and month label it sits under.
Needs: python3, pdftotext (poppler). Usage: python3 check_attestations.py usdp pyusd usdg paxg busd
"""
import collections, os, re, subprocess, sys, urllib.request
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
FULL = "January February March April May June July August September October November December".split()
D1 = re.compile(r"(%s)\s+(\d{1,2}),\s*(20\d\d)" % "|".join(FULL))
D2 = re.compile(r"(\d{1,2})\s+(%s),?\s+(20\d\d)" % "|".join(FULL))
D3 = re.compile(r"(?<![\d,] )\b(%s)\s+(20\d\d)\b" % "|".join(FULL))  # "December 2024" with no day
CACHE = os.environ.get("CACHE", "pdfs")

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "attestation-check"})
    return urllib.request.urlopen(req, timeout=60).read()

def links(asset):
    html = get(f"https://www.paxos.com/transparency/{asset}").decode("utf-8", "replace")
    year = None
    for m in re.finditer(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>|>\s*(20[12]\d)\s*<', html, re.S):
        if m.group(3):
            year = m.group(3)
            continue
        label = re.sub(r"\s+", " ", re.sub("<[^>]+>", "", m.group(2))).strip()
        if label in MON:
            yield year, label, m.group(1)

def report_month(text):
    dates = [(mo, y) for mo, d, y in D1.findall(text)] + [(mo, y) for d, mo, y in D2.findall(text)] + D3.findall(text)
    if not dates:
        return None
    mo, y = collections.Counter(dates).most_common(1)[0][0]
    return y, MON[FULL.index(mo)]

def main(assets):
    os.makedirs(CACHE, exist_ok=True)
    total = fail = 0
    for asset in assets:
        seen = collections.Counter()
        for year, label, url in links(asset):
            total += 1
            seen[(year, label)] += 1
            path = os.path.join(CACHE, os.path.basename(url))
            if not os.path.exists(path):
                open(path, "wb").write(get(url))
            text = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True).stdout
            problems = []
            pages = text.split("\f")[:-1] or [text]
            image_pages = sum(1 for p in pages if len(p.strip()) < 40)
            if image_pages == len(pages):
                problems.append(f"no text layer: {image_pages} of {len(pages)} pages are images")
            elif image_pages * 2 > len(pages):
                problems.append(f"mostly images: {image_pages} of {len(pages)} pages have no text")
            else:
                found = report_month(text)
                if found != (year, label):
                    problems.append(f"PDF is dated {found}, link says {label} {year}")
            if seen[(year, label)] > 1:
                problems.append(f"second link labelled {label} {year}")
            if problems:
                fail += 1
                print(f"FAIL {asset} {label} {year}: {'; '.join(problems)}  {url}")
    print(f"{total} links, {total - fail} pass, {fail} fail")
    return 1 if fail else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["usdg", "pyusd", "usdp", "paxg", "busd"]))
