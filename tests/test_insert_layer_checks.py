"""A refused insert_layer() is reported by add_text, new_canvas and describe_filter (#208).

The plugin runs with the PLUGIN error handler, so insert_layer() returns False
instead of raising when GIMP refuses the layer. Three calls ignored that and
went on with a layer that is in no image. Exits 0 on pass, 1 on fail.
"""
import sys
import unittest
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class InsertLayerCheckTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.module = load_plugin()
        self.plugin = self.module.MCPPlugin()
        self.gimp = self.module.Gimp
        for name, value in (("context_push", Mock()), ("context_pop", Mock()),
                            ("context_set_foreground", Mock()),
                            ("context_set_background", Mock()),
                            ("displays_flush", Mock())):
            patcher = patch.object(self.gimp, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def patch_gimp(self, **attrs):
        for name, value in attrs.items():
            patcher = patch.object(self.gimp, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_add_text_reports_a_refused_insert_and_frees_the_layer(self):
        image = Mock()
        image.insert_layer.return_value = False
        image.get_layers.return_value = []
        layer = Mock()
        self.patch_gimp(TextLayer=Mock(new=Mock(return_value=layer)), Unit=Mock())
        self.plugin._get_image = Mock(return_value=image)
        self.plugin._resolve_font = Mock(return_value=(Mock(get_name=Mock(return_value="Sans")), False))
        self.plugin._color = Mock()
        self.plugin._create_text_layer_pdb = Mock()
        result = self.plugin._add_text({"text": "Hello", "x": 1, "y": 2})
        self.assertEqual(result["status"], "error", result)
        self.assertIn("Inserting the text layer", result["error"])
        layer.delete.assert_called_once_with()
        layer.set_offsets.assert_not_called()
        self.plugin._create_text_layer_pdb.assert_not_called()

    def test_new_canvas_reports_a_refused_insert_and_deletes_the_image(self):
        image = Mock()
        image.set_resolution.return_value = True
        image.insert_layer.return_value = False
        layer = Mock()
        self.patch_gimp(Image=Mock(new=Mock(return_value=image)),
                        Layer=Mock(new=Mock(return_value=layer)),
                        ImageBaseType=Mock(), ImageType=Mock(), LayerMode=Mock())
        self.plugin._color = Mock()
        result = self.plugin._new_canvas({"width": 8, "height": 8})
        self.assertEqual(result["status"], "error", result)
        self.assertIn("Adding the layer to the new canvas", result["error"])
        image.delete.assert_called_once_with()
        layer.delete.assert_called_once_with()
        layer.fill.assert_not_called()

    def test_filter_color_defaults_gives_up_on_a_refused_insert(self):
        image = Mock()
        image.insert_layer.return_value = False
        layer = Mock()
        drawable_filter = Mock()
        self.patch_gimp(Image=Mock(new=Mock(return_value=image)),
                        Layer=Mock(new=Mock(return_value=layer)),
                        ImageBaseType=Mock(), ImageType=Mock(), LayerMode=Mock(),
                        DrawableFilter=drawable_filter)
        self.plugin._pspec_kind = Mock(return_value="color")
        pspecs = Mock()
        pspecs.length.return_value = 1
        pspecs.index.return_value = Mock(name="color")
        self.assertEqual(self.plugin._filter_color_defaults("gegl:x", pspecs), {})
        drawable_filter.new.assert_not_called()
        layer.delete.assert_called_once_with()
        image.delete.assert_called_once_with()


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
