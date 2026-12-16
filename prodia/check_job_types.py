#!/usr/bin/env python3
"""Fail when the Prodia docs name a job type that has no job-type reference page.

Reads two public files:
  https://docs.prodia.com/llms.txt       -> the "## Job Types" list (the reference pages)
  https://docs.prodia.com/llms-full.txt  -> every docs page, each starting with "Source: <url>"
Every `inference.*.vN` id mentioned on any page must be in the reference list.

  python3 check_job_types.py           # check the live docs
  python3 check_job_types.py --test    # run the fixture tests
"""
import re
import sys
import urllib.request

ID = re.compile(r"\binference\.[a-z0-9][a-z0-9.-]*\.v\d+(?![\w-])(?!\.\w)")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "docs-check"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


def reference_ids(llms_txt):
    section = llms_txt.split("## Job Types", 1)[1] if "## Job Types" in llms_txt else ""
    section = re.split(r"\n## ", section, maxsplit=1)[0]
    return set(re.findall(r"\[(inference\.[^\]]+)\]", section))


def schema_aliases(llms_full):
    """Ids a job-type schema accepts in its "type" enum (documented aliases)."""
    out = set()
    for m in re.finditer(r'"type":\s*\{\s*"type":\s*"string",\s*"enum":\s*\[(.*?)\]', llms_full, re.S):
        out |= set(re.findall(r'"(inference\.[^"]+)"', m.group(1)))
    return out


def pages(llms_full):
    """Yield (source_url, text) for each page in llms-full.txt."""
    marks = list(re.finditer(r"^Source: (\S+)", llms_full, flags=re.M))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(llms_full)
        yield m.group(1), llms_full[m.end():end]


def unknown_ids(llms_txt, llms_full):
    ref = reference_ids(llms_txt) | schema_aliases(llms_full)
    found = {}
    for url, text in pages(llms_full):
        for jid in set(ID.findall(text)):
            if jid not in ref:
                found.setdefault(jid, set()).add(url)
    return ref, found


def report(ref, found):
    print(f"documented job types (reference pages + schema aliases): {len(ref)}")
    print(f"ids mentioned in the docs with no reference page: {len(found)}")
    for jid in sorted(found):
        partner = jid.replace("inference.", "inference.partner.", 1)
        hint = f"  (reference has {partner})" if partner in ref else ""
        print(f"  {jid}{hint}")
        for url in sorted(found[jid]):
            print(f"      named on {url}")
    return 1 if found else 0


def test():
    llms = "# Docs\n## Job Types\n- [inference.a.txt2img.v1](x)\n- [inference.partner.b.txt2vid.v1](x)\n## Other\n- [inference.zzz.v1](x)\n"
    full = (
        "# Pricing\n\nSource: https://d/pricing/\n\n`inference.a.txt2img.v1` `inference.b.txt2vid.v1`\n"
        "# Guide\n\nSource: https://d/guide/\n\n```sh\n# a shell comment\n```\ntype: \"inference.c.img2vec.v1\"\n"
        "# Ok\n\nSource: https://d/ok/\n\ninference.a.txt2img.v1 and inference.partner.b.txt2vid.v1\n"
        '"type": { "type": "string", "enum": [ "inference.a.txt2img.v0" ] }\n'
        "inference.a.txt2img.v0 inference.recraft.v4.txt2vec.v1\n"
    )
    cases = []
    ref, found = unknown_ids(llms, full)
    cases.append(("reads only the Job Types section", reference_ids(llms) == {"inference.a.txt2img.v1", "inference.partner.b.txt2vid.v1"}))
    cases.append(("flags a priced id with no page", "inference.b.txt2vid.v1" in found))
    cases.append(("flags an id used in a guide", found.get("inference.c.img2vec.v1") == {"https://d/guide/"}))
    cases.append(("keeps documented ids", "inference.a.txt2img.v1" not in found))
    cases.append(("schema enum aliases count as documented", "inference.a.txt2img.v0" not in found))
    cases.append(("reads a dotted name like recraft.v4 whole", "inference.recraft.v4.txt2vec.v1" in found and "inference.recraft.v4" not in found))
    cases.append(("exact count", len(found) == 3))
    _, none = unknown_ids(llms, "# Ok\n\nSource: https://d/ok/\n\ninference.a.txt2img.v1\n")
    cases.append(("clean docs pass", none == {}))
    cases.append(("ignores ids without a version", ID.findall("inference.a.txt2img and inference.a.txt2img.v12.") == ["inference.a.txt2img.v12"]))
    ok = sum(1 for _, p in cases if p)
    for name, p in cases:
        print(("pass " if p else "FAIL ") + name)
    print(f"pass {ok}, fail {len(cases) - ok}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    if "--test" in sys.argv:
        sys.exit(test())
    ref, found = unknown_ids(get("https://docs.prodia.com/llms.txt"), get("https://docs.prodia.com/llms-full.txt"))
    sys.exit(report(ref, found))
