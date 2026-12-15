import unittest
from check_install import find_links_versions, documented_command, resolved_version, check
PYPI = ["3.46.0.11", "3.46.0.12", "3.48.0.1"]
FL = find_links_versions('<meta http-equiv="refresh" content="0; url=/h2o/rel-3.46.0/12/Python/h2o-3.46.0.12-py2.py3-none-any.whl" />')
TODAY = "pip install -f http://h2o-release.s3.amazonaws.com/h2o/latest_stable_Py.html h2o"
FIXED = 'pip install "h2o==3.46.0.12"'

class T(unittest.TestCase):
    def test_find_links_parse(self): self.assertEqual(FL, ["3.46.0.12"])
    def test_numeric_not_string_order(self): self.assertEqual(resolved_version("pip install h2o", ["3.9.0.1", "3.10.0.1"], []), "3.10.0.1")
    def test_today_installs_pypi_max(self): self.assertEqual(resolved_version(TODAY, PYPI, FL), "3.48.0.1")
    def test_today_fails_check(self): self.assertEqual(check("3.46.0.12", TODAY, PYPI, FL), (False, "3.48.0.1"))
    def test_pinned_passes(self): self.assertEqual(check("3.46.0.12", FIXED, PYPI, FL), (True, "3.46.0.12"))
    def test_before_3_48_today_cmd_was_fine(self): self.assertTrue(check("3.46.0.12", TODAY, PYPI[:2], FL)[0])
    def test_extract_command(self):
        html = "<p>Use pip to install the H2O-3 Python module.</p><pre>pip install -f http://h2o-release.s3.amazonaws.com/h2o/latest_stable_Py.html h2o</pre>"
        self.assertEqual(documented_command(html), TODAY)
    def test_extract_pinned(self): self.assertEqual(documented_command("<pre>pip install h2o==3.46.0.12</pre>"), "pip install h2o==3.46.0.12")

if __name__ == "__main__":
    unittest.main()
