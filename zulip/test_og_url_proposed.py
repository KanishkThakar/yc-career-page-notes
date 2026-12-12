# Proposed addition to zerver/tests/test_middleware.py (OpenGraphTest). Needs Zulip's dev environment to run.
def test_og_url_matches_canonical_on_portico(self) -> None:
    for path in ["/", "/api/", "/jobs/", "/integrations/"]:
        response = self.client_get(path, subdomain="")
        self.assertEqual(response.status_code, 200)
        bs = BeautifulSoup(response.content, features="lxml")
        canonical = assert_is_not_none(bs.select_one('link[rel="canonical"]')).get("href")
        og_url = assert_is_not_none(bs.select_one('meta[property="og:url"]')).get("content")
        self.assertEqual(og_url, canonical)
