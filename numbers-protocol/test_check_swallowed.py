import unittest
from check_swallowed import swallowed
LIVE = '<p>please submit your resume and cover letter to \\<recruit AT numbersprotocol.io> for consideration.</p>'
FIXED = '<p>please submit your resume and cover letter to <a href="mailto:recruit@numbersprotocol.io">recruit@numbersprotocol.io</a> for consideration.</p>'
class T(unittest.TestCase):
    def test_live_job_post_is_flagged(self): self.assertEqual(swallowed(LIVE), ['<recruit AT numbersprotocol.io>'])
    def test_fixed_job_post_is_clean(self): self.assertEqual(swallowed(FIXED), [])
    def test_real_tags_pass(self): self.assertEqual(swallowed('<div class="x"><img src="a.png" alt="b"><br></div>'), [])
    def test_code_blocks_ignored(self): self.assertEqual(swallowed('<pre><code>&lt;nid&gt; <nid></code></pre>'), [])
    def test_custom_elements_pass(self): self.assertEqual(swallowed('<md-tabs></md-tabs>'), [])
    def test_other_placeholders_flagged(self): self.assertEqual(swallowed('<p>Authorization: token <YOUR_CAPTURE_TOKEN></p>'), ['<YOUR_CAPTURE_TOKEN>'])
if __name__ == '__main__': unittest.main(verbosity=2)
