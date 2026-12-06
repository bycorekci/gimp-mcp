"""select_*/fill_*/draw_* shapes select with the context's feather off (#166).

call_api code can leave Gimp.context_set_feather(True) set, and GIMP applies
the context's feather to every selection made afterwards.
"""
import sys
import unittest
from unittest.mock import Mock, call, patch

from test_pdb_status import install_gi_stub, load_plugin


class SelectionFeatherTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.module = load_plugin()
        self.plugin = self.module.MCPPlugin()
        self.calls = Mock()
        self.plugin._get_image = Mock(return_value=self.calls.image)
        self.plugin._resolve_layer = Mock(return_value=self.calls.layer)
        self.plugin._check_writable = Mock()
        self.plugin._check_ok = Mock()
        self.plugin._run_pdb = Mock()
        self.plugin._lookup_pdb = Mock()
        self.plugin._channel_ops_from_string = Mock(return_value="op")
        gimp = self.module.Gimp
        for name, mock in (
            ("context_push", self.calls.push),
            ("context_pop", self.calls.pop),
            ("context_set_feather", self.calls.set_feather),
            ("displays_flush", self.calls.flush),
        ):
            patcher = patch.object(gimp, name, mock, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        for name in ("context_set_opacity", "context_set_paint_mode",
                     "context_set_foreground", "context_set_stroke_method",
                     "context_set_line_width"):
            patcher = patch.object(gimp, name, Mock(), create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(gimp.Selection, "none", Mock(), create=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_tool(self, handler, params):
        result = getattr(self.plugin, handler)(params)
        self.assertEqual(result["status"], "success", result)

    def test_every_shape_tool_turns_feather_off_before_selecting(self):
        rect = {"x": 30, "y": 30, "width": 40, "height": 40}
        cases = (
            ("_select_rectangle", rect, "image.select_rectangle"),
            ("_select_ellipse", rect, "image.select_ellipse"),
            ("_fill_rectangle", rect, "image.select_rectangle"),
            ("_fill_ellipse", rect, "image.select_ellipse"),
            ("_draw_rectangle", rect, "image.select_rectangle"),
            ("_draw_ellipse", rect, "image.select_ellipse"),
        )
        for handler, params, method in cases:
            with self.subTest(handler=handler):
                self.calls.reset_mock()
                self.run_tool(handler, params)
                names = [c[0] for c in self.calls.mock_calls]
                select = names.index(method)
                # Last push/set_feather/pop group opened before the selection
                # that has not been closed yet when the selection runs.
                depth = 0
                feather_off_open = False
                for n in names[:select]:
                    if n == "push":
                        depth += 1
                    elif n == "pop":
                        depth -= 1
                    elif n == "set_feather":
                        feather_off_open = depth > 0
                self.assertTrue(feather_off_open,
                                f"{handler} selected with the context's feather left as is: {names}")
        self.assertEqual(self.calls.set_feather.call_args_list[0], call(False))

    def test_tool_feather_is_applied_by_the_tool_alone(self):
        with patch.object(self.module.Gimp.Selection, "feather", self.calls.feather, create=True):
            self.run_tool("_select_rectangle",
                          {"x": 0, "y": 0, "width": 10, "height": 10, "feather": 5})
        names = [c[0] for c in self.calls.mock_calls]
        self.assertLess(names.index("pop"), names.index("feather"))

    def test_context_is_popped_when_the_selection_fails(self):
        self.calls.image.select_rectangle.side_effect = RuntimeError("boom")
        result = self.plugin._select_rectangle({"x": 0, "y": 0, "width": 10, "height": 10})
        self.assertEqual(result["status"], "error")
        self.assertEqual(self.calls.pop.call_count, self.calls.push.call_count)


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
