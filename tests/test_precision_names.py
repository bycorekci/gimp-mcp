import unittest

from test_pdb_status import install_gi_stub, load_plugin


class PrecisionNameTests(unittest.TestCase):
    def setUp(self):
        install_gi_stub()
        self.plugin = load_plugin().MCPPlugin()

    def test_gimp3_names(self):
        # Gimp.Precision numbers (GIMP 3.2) and the names GIMP 3 gives them.
        cases = {
            100: "U8_LINEAR", 150: "U8_NON_LINEAR", 175: "U8_PERCEPTUAL",
            250: "U16_NON_LINEAR", 375: "U32_PERCEPTUAL", 575: "HALF_PERCEPTUAL",
            600: "FLOAT_LINEAR", 650: "FLOAT_NON_LINEAR", 775: "DOUBLE_PERCEPTUAL",
        }
        for number, name in cases.items():
            with self.subTest(number=number):
                self.assertEqual(self.plugin._precision_to_string(number), name)

    def test_unknown_number_is_still_reported(self):
        self.assertEqual(self.plugin._precision_to_string(999), "precision-999")


if __name__ == "__main__":
    unittest.main()
