import json, unittest
from attraction_ld import attraction_ld, consistency_issues

ITEMS = {i["name"]: i for i in json.load(open("pattaya_items.json"))}  # the live Pattaya guide, 11 Dec 2026


class TestPattayaGuide(unittest.TestCase):
    def test_south_pattaya_points_at_a_bridge(self):
        issues = consistency_issues(ITEMS["South Pattaya (neighborhood)"])
        self.assertTrue(any("name/url mismatch" in i for i in issues))

    def test_shared_words_are_not_flagged(self):
        # "Central Pattaya" links to central-festival-pattaya-beach: related, so no mismatch
        issues = consistency_issues(ITEMS["Central Pattaya (neighborhood)"])
        self.assertFalse(any("name/url mismatch" in i for i in issues))

    def test_six_zero_review_ratings_found(self):
        flagged = [n for n, i in ITEMS.items() if any("0 reviews" in x for x in consistency_issues(i))]
        self.assertEqual(len(flagged), 6)

    def test_matching_entry_is_clean_apart_from_host(self):
        issues = consistency_issues(ITEMS["The Sanctuary of Truth"])
        self.assertEqual(issues, ["non-canonical host: www.airial.travel"])

    def test_zero_review_rating_is_dropped(self):
        ld = attraction_ld(ITEMS["Jomtien (neighborhood)"])
        self.assertNotIn("aggregateRating", ld)

    def test_real_rating_is_kept(self):
        ld = attraction_ld(ITEMS["Wat Phra Yai (Big Buddha Hill)"])
        self.assertEqual(ld["aggregateRating"]["reviewCount"], 14915)

    def test_url_moves_to_apex(self):
        for item in ITEMS.values():
            self.assertTrue(attraction_ld(item)["url"].startswith("https://airial.travel/"))

    def test_no_zero_ratings_left_in_guide(self):
        for item in ITEMS.values():
            r = attraction_ld(item).get("aggregateRating")
            self.assertTrue(r is None or r["ratingValue"] >= r["worstRating"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
