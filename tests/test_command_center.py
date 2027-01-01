import unittest
from branding.content import content_key
class ContentTest(unittest.TestCase):
    def test_normalized_duplicate(self):
        self.assertEqual(content_key({"body":"Hello  world"}),content_key({"body":" hello WORLD "}))
