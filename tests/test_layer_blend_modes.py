import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class LayerBlendModeTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        module = self.module = load_plugin()
        self.plugin = module.MCPPlugin()
        self.image = Mock()
        self.layer = Mock()
        self.layer_new = Mock(return_value=self.layer)
        self.image.get_base_type.return_value = 0
        self.multiply = object()
        self.hard_light = object()
        modes = Mock(NORMAL=object(), MULTIPLY=self.multiply, HARDLIGHT=self.hard_light)
        self.plugin._get_image = Mock(return_value=self.image)
        self.plugin._resolve_layer = Mock(return_value=self.layer)
        gimp = patch.multiple(
            module.Gimp,
            LayerMode=modes,
            Layer=Mock(new=self.layer_new),
            ImageBaseType=SimpleNamespace(RGB=0, GRAY=1, INDEXED=2),
            ImageType=SimpleNamespace(RGBA_IMAGE=0, GRAYA_IMAGE=1, INDEXEDA_IMAGE=2),
            FillType=SimpleNamespace(TRANSPARENT=0),
            MAX_IMAGE_SIZE=524288,
            create=True,
        )
        gimp.start()
        self.addCleanup(gimp.stop)

    def test_create_layer_rejects_unknown_blend_mode_before_allocating_layer(self):
        result = self.plugin._create_layer(
            {"width": 32, "height": 32, "blend_mode": "MULITPLY"}
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("Unknown blend_mode 'MULITPLY'", result["error"])
        self.assertIn("MULTIPLY", result["error"])
        self.layer_new.assert_not_called()
        self.image.insert_layer.assert_not_called()

    def test_set_layer_properties_rejects_unknown_blend_mode_before_edits(self):
        result = self.plugin._set_layer_properties(
            {"blend_mode": "MULITPLY", "opacity": 20, "visible": False}
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("Unknown blend_mode 'MULITPLY'", result["error"])
        self.image.undo_group_start.assert_not_called()
        self.assertEqual(self.layer.mock_calls, [])

    def test_create_layer_accepts_blend_mode_alias(self):
        result = self.plugin._create_layer(
            {"width": 32, "height": 24, "blend_mode": "hard-light"}
        )
        self.assertEqual(result["status"], "success", result)
        self.layer_new.assert_called_once_with(
            self.image, "New Layer", 32, 24, 0, 100.0, self.hard_light
        )
        self.image.insert_layer.assert_called_once_with(self.layer, None, -1)

    def test_create_layer_rejects_empty_blend_mode_before_allocating_layer(self):
        result = self.plugin._create_layer(
            {"width": 32, "height": 32, "blend_mode": ""}
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("Unknown blend_mode ''", result["error"])
        self.layer_new.assert_not_called()
        self.image.insert_layer.assert_not_called()

    def test_set_layer_properties_leaves_omitted_blend_mode_unchanged(self):
        for blend_mode in (None, ""):
            with self.subTest(blend_mode=blend_mode):
                self.layer.reset_mock()
                result = self.plugin._set_layer_properties(
                    {"blend_mode": blend_mode, "opacity": 20, "visible": False}
                )
                self.assertEqual(result["status"], "success", result)
                self.layer.set_mode.assert_not_called()
                self.layer.set_opacity.assert_called_once_with(20.0)
                self.layer.set_visible.assert_called_once_with(False)

    def test_set_layer_properties_accepts_blend_mode_aliases(self):
        for name, mode in (
            ("multiply", self.multiply),
            ("HARD_LIGHT", self.hard_light),
            (" Hard Light ", self.hard_light),
            ("hard-light", self.hard_light),
        ):
            with self.subTest(name=name):
                self.layer.reset_mock()
                result = self.plugin._set_layer_properties({"blend_mode": name})
                self.assertEqual(result["status"], "success")
                self.layer.set_mode.assert_called_once_with(mode)

    def test_other_layer_modes_are_taken_by_their_nick(self):
        class Mode:
            def __init__(self, nick):
                self.value_nick = nick

        addition, legacy, grain = Mode("addition"), Mode("normal-legacy"), Mode("grain-extract")
        values = {i: m for i, m in enumerate((addition, legacy, grain))}
        modes = Mock(NORMAL=object(), MULTIPLY=self.multiply, __enum_values__=values)
        with patch.object(self.module.Gimp, "LayerMode", modes):
            for name, mode in (("ADDITION", addition), ("addition", addition),
                               ("NORMAL_LEGACY", legacy), ("normal-legacy", legacy),
                               ("Grain Extract", grain)):
                with self.subTest(name=name):
                    self.layer.reset_mock()
                    result = self.plugin._set_layer_properties({"blend_mode": name})
                    self.assertEqual(result["status"], "success", result)
                    self.layer.set_mode.assert_called_once_with(mode)
            # every name _blend_mode_to_string reports for them is taken back
            for mode in (addition, legacy, grain):
                name = self.plugin._blend_mode_to_string(mode)
                self.assertIs(self.plugin._blend_mode_from_string(name), mode)
            result = self.plugin._set_layer_properties({"blend_mode": "NOPE"})
            self.assertEqual(result["status"], "error")
            self.assertIn("Unknown blend_mode 'NOPE'", result["error"])


if __name__ == "__main__":
    unittest.main()
