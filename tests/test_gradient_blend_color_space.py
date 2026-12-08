"""Offline test: gradient_fill resets the context's gradient blend colour space (#145).

A value left in the context by an earlier call_api call would otherwise change
the colours of the fill.

Run: uv run python tests/test_gradient_blend_color_space.py
"""
import unittest
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class GradientBlendColorSpaceTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.module = load_plugin()
        self.plugin = self.module.MCPPlugin()

    def test_gradient_fill_resets_blend_color_space(self):
        gimp = Mock()
        p = patch.object(self.module, "Gimp", gimp)
        p.start()
        self.addCleanup(p.stop)
        image = Mock()
        image.get_width.return_value = 300
        image.get_height.return_value = 200
        layer = Mock()
        layer.get_offsets.return_value = (True, 0, 0)
        layer.edit_gradient_fill.return_value = True
        self.plugin._get_image = Mock(return_value=image)
        self.plugin._resolve_layer = Mock(return_value=layer)
        self.plugin._check_writable = Mock()
        self.plugin._color = Mock(side_effect=lambda c: c)
        result = self.plugin._gradient_fill({})
        self.assertEqual(result["status"], "success", result)
        gimp.context_set_gradient_blend_color_space.assert_called_once_with(
            gimp.GradientBlendColorSpace.RGB_PERCEPTUAL)


if __name__ == "__main__":
    unittest.main()
