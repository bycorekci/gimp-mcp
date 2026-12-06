"""select_*/fill_*/draw_* shapes select with the context's feather off and antialias on (#166).

call_api code can leave Gimp.context_set_feather(True) or Gimp.context_set_antialias(False)
set, and GIMP applies the context's settings to every selection made afterwards.
"""
import sys
import unittest
from unittest.mock import Mock, patch

from test_pdb_status import install_gi_stub, load_plugin


class FakeContext:
    """Context that keeps state: push/pop use a stack, and selections record it."""

    def __init__(self):
        self.state = {"feather": True, "antialias": False}  # as call_api left it
        self.stack = []
        self.at_selection = []

    def push(self):
        self.stack.append(dict(self.state))

    def pop(self):
        self.state = self.stack.pop()

    def set_feather(self, value):
        self.state["feather"] = value

    def set_antialias(self, value):
        self.state["antialias"] = value

    def record_selection(self, *args, **kwargs):
        self.at_selection.append(dict(self.state))


class SelectionContextTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.module = load_plugin()
        self.plugin = self.module.MCPPlugin()
        self.ctx = FakeContext()
        self.image = Mock()
        self.image.select_rectangle.side_effect = self.ctx.record_selection
        self.image.select_ellipse.side_effect = self.ctx.record_selection
        self.plugin._get_image = Mock(return_value=self.image)
        self.plugin._resolve_layer = Mock(return_value=Mock())
        self.plugin._check_writable = Mock()
        self.plugin._check_ok = Mock()
        self.plugin._run_pdb = Mock()
        self.plugin._lookup_pdb = Mock()
        self.plugin._channel_ops_from_string = Mock(return_value="op")
        gimp = self.module.Gimp
        for name, fake in (
            ("context_push", self.ctx.push),
            ("context_pop", self.ctx.pop),
            ("context_set_feather", self.ctx.set_feather),
            ("context_set_antialias", self.ctx.set_antialias),
        ):
            patcher = patch.object(gimp, name, fake, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        for name in ("displays_flush", "context_set_opacity", "context_set_paint_mode",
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

    def test_every_shape_tool_selects_with_feather_off_and_antialias_on(self):
        rect = {"x": 30, "y": 30, "width": 40, "height": 40}
        for handler in ("_select_rectangle", "_select_ellipse", "_fill_rectangle",
                        "_fill_ellipse", "_draw_rectangle", "_draw_ellipse"):
            with self.subTest(handler=handler):
                self.ctx.at_selection.clear()
                self.run_tool(handler, rect)
                self.assertEqual(self.ctx.at_selection,
                                 [{"feather": False, "antialias": True}])
                self.assertEqual(self.ctx.state, {"feather": True, "antialias": False})
                self.assertEqual(self.ctx.stack, [])

    def test_tool_feather_is_applied_by_the_tool_alone(self):
        feather = Mock()
        with patch.object(self.module.Gimp.Selection, "feather", feather, create=True):
            self.run_tool("_select_rectangle",
                          {"x": 0, "y": 0, "width": 10, "height": 10, "feather": 5})
        self.assertTrue(feather.called)

    def test_context_is_restored_when_the_selection_fails(self):
        self.image.select_rectangle.side_effect = RuntimeError("boom")
        result = self.plugin._select_rectangle({"x": 0, "y": 0, "width": 10, "height": 10})
        self.assertEqual(result["status"], "error")
        self.assertEqual(self.ctx.state, {"feather": True, "antialias": False})
        self.assertEqual(self.ctx.stack, [])


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
