import unittest

from run_cleaned import cleaned_line


class SourceTests(unittest.TestCase):
    def test_only_known_terminal_space_is_removed(self):
        self.assertEqual(cleaned_line(" 100; -1.20; 0.000; 0.8; \r\n"), " 100; -1.20; 0.000; 0.8;\n")
        self.assertEqual(cleaned_line("x;y;z ;g\r\n"), "x;y;z ;g\n")
        self.assertEqual(cleaned_line("100;1;0.8;1; x\r\n"), "100;1;0.8;1; x\n")
