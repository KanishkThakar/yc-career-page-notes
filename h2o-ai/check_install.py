"""check_install.py: fail the docs build if the documented pip command would
install a different h2o version than the docs (and latest_stable) describe.

pip, given `-f <find-links>` plus PyPI, installs the highest version it can see.
So the version the command installs is max(PyPI versions, versions on the
find-links page), not the version the find-links page points at.
usage: python3 check_install.py
"""
import json, re, sys, urllib.request

PYPI = "https://pypi.org/pypi/h2o/json"
FIND_LINKS = "https://h2o-release.s3.amazonaws.com/h2o/latest_stable_Py.html"
DOCS = "https://docs.h2o.ai/h2o/latest-stable/h2o-docs/downloading.html"

def vkey(v):
    return tuple(int(x) for x in v.split("."))

def find_links_versions(page):
    return re.findall(r"h2o-(\d+(?:\.\d+){3})-py", page)

def documented_command(docs_html):
    m = re.search(r"pip install[^<\n]*?h2o(?:==[\d.]+)?(?=\s|<|$)", re.sub(r"<[^>]+>", "", docs_html))
    return m.group(0) if m else None

def resolved_version(cmd, pypi_versions, fl_versions):
    pin = re.search(r"h2o==([\d.]+)", cmd)
    if pin:
        return pin.group(1)
    pool = list(pypi_versions) + (list(fl_versions) if " -f " in f" {cmd} " else [])
    return max(pool, key=vkey)

def check(docs_version, cmd, pypi_versions, fl_versions):
    got = resolved_version(cmd, pypi_versions, fl_versions)
    return got == docs_version, got

def fetch(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "docs-check"}), timeout=30).read().decode()

if __name__ == "__main__":
    pypi = list(json.loads(fetch(PYPI))["releases"])
    fl = find_links_versions(fetch(FIND_LINKS))
    docs = fetch(DOCS)
    docs_version = re.search(r"H2O (\d+(?:\.\d+){3}) documentation", docs).group(1)
    cmd = documented_command(docs)
    ok, got = check(docs_version, cmd, pypi, fl)
    print(f"docs describe {docs_version}; documented command: {cmd!r}; installs {got}")
    sys.exit(0 if ok else 1)
