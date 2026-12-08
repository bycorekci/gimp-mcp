"""set_active_image reports a window GIMP refused to raise (#145, item 5).

The plugin runs with the PLUGIN error handler, so display.present() returns
False instead of raising when GIMP refuses. set_active_image ignored that and
reported success. Exits 0 on pass, 1 on fail.
"""
import sys
import unittest
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class SetActiveImagePresentTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.module = load_plugin()
        self.plugin = self.module.MCPPlugin()
        patcher = patch.object(self.module.Gimp, "displays_flush", Mock(), create=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.image = Mock()
        self.image.get_id.return_value = 7
        self.plugin._get_image = Mock(return_value=self.image)
        self.display = Mock()
        self.display.is_valid.return_value = True
        self.plugin._displays = {7: self.display}

    def test_refused_present_is_an_error(self):
        self.display.present.return_value = False
        result = self.plugin._set_active_image({"image_index": 0})
        self.assertEqual(result["status"], "error")
        self.assertIn("Raising the image window", result["error"])

    def test_accepted_present_is_a_success(self):
        self.display.present.return_value = True
        result = self.plugin._set_active_image({"image_index": 0})
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["results"]["image_id"], 7)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
