"""Offline test: crop_to_selection(autocrop=true) with nothing to trim leaves the image alone (#163).

gimp-image-autocrop marks the image as changed even when it trims nothing, so the
plugin autocrops a copy first and only crops the real image if the size changes.

Run: uv run python tests/test_autocrop_nothing_to_trim.py
"""
import unittest
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class AutocropTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.module = load_plugin()
        self.plugin = self.module.MCPPlugin()
        p = patch.object(self.module, "Gimp", Mock())
        p.start()
        self.addCleanup(p.stop)
        self.runs = []
        self.plugin._run_autocrop = Mock(side_effect=self.runs.append)

    def image(self, size, probe_size):
        probe = Mock()
        probe.get_width.return_value, probe.get_height.return_value = probe_size
        probe.is_valid.return_value = True
        image = Mock()
        image.get_width.return_value, image.get_height.return_value = size
        image.duplicate.return_value = probe
        self.plugin._get_image = Mock(return_value=image)
        return image, probe

    def test_nothing_to_trim_leaves_the_image_unchanged(self):
        image, probe = self.image((100, 80), (100, 80))
        r = self.plugin._crop_to_selection({"autocrop": True})
        self.assertEqual(r["status"], "success", r)
        self.assertIs(r["results"]["cropped"], False)
        self.assertEqual((r["results"]["width"], r["results"]["height"]), (100, 80))
        self.assertEqual(self.runs, [probe])
        image.undo_group_start.assert_not_called()
        probe.delete.assert_called_once()

    def test_trimmable_image_is_cropped(self):
        image, probe = self.image((100, 80), (30, 25))
        r = self.plugin._crop_to_selection({"autocrop": True})
        self.assertEqual(r["status"], "success", r)
        self.assertIs(r["results"]["cropped"], True)
        self.assertEqual(self.runs, [probe, image])
        image.undo_group_start.assert_called_once()
        probe.delete.assert_called_once()


if __name__ == "__main__":
    unittest.main()
