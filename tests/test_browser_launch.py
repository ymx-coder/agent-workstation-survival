import unittest
from unittest.mock import Mock, patch

from playwright.sync_api import Error

from ui_smoke import launch_browser


class LaunchBrowserTests(unittest.TestCase):
    def test_default_uses_playwright_browser(self):
        chromium = Mock()
        with patch.dict("os.environ", {}, clear=True):
            self.assertIs(launch_browser(chromium), chromium.launch.return_value)
        self.assertEqual(chromium.launch.call_count, 1)
        self.assertNotIn("executable_path", chromium.launch.call_args.kwargs)
        self.assertNotIn("channel", chromium.launch.call_args.kwargs)

    def test_explicit_executable_takes_precedence(self):
        chromium = Mock()
        with patch.dict("os.environ", {"CHROMIUM_PATH": "custom-chromium"}, clear=True):
            self.assertIs(launch_browser(chromium), chromium.launch.return_value)
        self.assertEqual(chromium.launch.call_count, 1)
        self.assertEqual(chromium.launch.call_args.kwargs["executable_path"], "custom-chromium")

    def test_windows_missing_browser_uses_system_chrome(self):
        chromium = Mock()
        browser = object()
        chromium.launch.side_effect = [Error("Executable doesn't exist at..."), browser]
        with patch.dict("os.environ", {}, clear=True), patch("ui_smoke.sys.platform", "win32"):
            self.assertIs(launch_browser(chromium), browser)
        self.assertEqual(chromium.launch.call_count, 2)
        self.assertEqual(chromium.launch.call_args.kwargs["channel"], "chrome")

    def test_nonwindows_missing_browser_reports_install_error(self):
        chromium = Mock()
        chromium.launch.side_effect = Error("Executable doesn't exist at...")
        with patch.dict("os.environ", {}, clear=True), patch("ui_smoke.sys.platform", "linux"):
            with self.assertRaises(Error):
                launch_browser(chromium)
        self.assertEqual(chromium.launch.call_count, 1)

    def test_other_windows_launch_error_is_not_hidden(self):
        chromium = Mock()
        chromium.launch.side_effect = Error("Browser process exited")
        with patch.dict("os.environ", {}, clear=True), patch("ui_smoke.sys.platform", "win32"):
            with self.assertRaises(Error):
                launch_browser(chromium)
        self.assertEqual(chromium.launch.call_count, 1)

    def test_invalid_explicit_path_does_not_fall_back(self):
        chromium = Mock()
        chromium.launch.side_effect = Error("Executable doesn't exist at...")
        with patch.dict("os.environ", {"CHROMIUM_PATH": "invalid"}, clear=True), patch("ui_smoke.sys.platform", "win32"):
            with self.assertRaises(Error):
                launch_browser(chromium)
        self.assertEqual(chromium.launch.call_count, 1)


if __name__ == "__main__":
    unittest.main()
