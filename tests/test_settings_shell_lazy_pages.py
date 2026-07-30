"""Tests for on-demand construction of the settings pages.

Page controllers are resolved by package and class name instead of being
imported at module level, so these tests replace what the former static imports
guaranteed: every registered name must resolve, no page may be built before it
is selected, and a page's position must not depend on the order pages happen to
be visited in.
"""

import ast
import subprocess
import sys
import unittest
from pathlib import Path

from PyQt6.QtWidgets import QWidget

from qt_test_case import QtTestCase

from zapzap.features.settings.shell.settings_controller import (
    SettingsController,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
MAIN_WINDOW_CONTROLLER = (
    REPOSITORY_ROOT / "zapzap" / "ui" / "main_window"
    / "main_window_controller.py"
)
SETTINGS_SHELL_MODULE = "zapzap.features.settings.shell.settings_controller"


class _FakeMainWindow(QWidget):
    """Stand-in for the window SettingsController wires its buttons to."""

    def close_settings(self):
        """Called only when the close button is activated."""


class SettingsShellLazyPageTests(QtTestCase):
    def setUp(self):
        super().setUp()
        self.window = _FakeMainWindow()
        self.addCleanup(self.window.deleteLater)
        # SettingsController reads the main window off the application.
        previous = getattr(type(self.app), "getWindow", None)
        self.app.getWindow = lambda: self.window
        self.addCleanup(self._restore_get_window, previous)

    def _restore_get_window(self, previous):
        try:
            del self.app.getWindow
        except AttributeError:
            pass
        if previous is not None:
            type(self.app).getWindow = previous

    def _controller(self):
        controller = SettingsController()
        self.addCleanup(controller.deleteLater)
        return controller

    @staticmethod
    def _built(controller):
        return [
            entry.controller
            for entry in controller.entries
            if entry.widget is not None
        ]

    def test_registers_every_page_in_the_sidebar(self):
        controller = self._controller()

        self.assertEqual(len(controller.entries), 11)
        self.assertEqual(len(controller.sidebar.items), 11)

    def test_builds_only_the_default_page(self):
        controller = self._controller()

        self.assertEqual(self._built(controller),
                         ["AccountsSettingsController"])
        self.assertEqual(controller.pages.count(), 1)
        self.assertEqual(controller.current_page_position(), 0)

    def test_selecting_a_page_builds_it_once(self):
        controller = self._controller()

        first = controller.select_page(3)
        second = controller.select_page(3)

        self.assertIsNotNone(first)
        self.assertIs(first, second)
        self.assertEqual(controller.pages.count(), 2)

    def test_position_does_not_depend_on_visit_order(self):
        controller = self._controller()

        controller.select_page(7)
        self.assertEqual(controller.current_page_position(), 7)

        controller.select_page(2)
        self.assertEqual(controller.current_page_position(), 2)

        # Returning to a page built later must still report its own position.
        controller.select_page(7)
        self.assertEqual(controller.current_page_position(), 7)

    def test_open_about_selects_the_last_page(self):
        controller = self._controller()

        controller.open_about()

        self.assertEqual(
            controller.current_page_position(), len(controller.entries) - 1
        )
        self.assertEqual(
            type(controller.pages.currentWidget()).__name__,
            "AboutSettingsController",
        )

    def test_out_of_range_selection_is_ignored(self):
        controller = self._controller()
        current = controller.pages.currentWidget()

        self.assertIsNone(controller.select_page(-1))
        self.assertIsNone(controller.select_page(len(controller.entries)))
        self.assertIs(controller.pages.currentWidget(), current)

    def test_only_the_selected_sidebar_button_is_disabled(self):
        controller = self._controller()

        controller.select_page(5)

        disabled = [
            entry.controller
            for entry in controller.entries
            if not entry.button.isEnabled()
        ]
        self.assertEqual(disabled, [controller.entries[5].controller])

    def test_every_registered_controller_resolves_and_builds(self):
        # Dynamic imports move a typo in a page name from import time to the
        # moment a user clicks that sidebar entry, so build all of them here.
        controller = self._controller()

        for position, entry in enumerate(controller.entries):
            with self.subTest(page=entry.controller):
                self.assertIsNotNone(controller.select_page(position))

        self.assertEqual(controller.pages.count(), len(controller.entries))


class SettingsShellImportGraphTests(unittest.TestCase):
    def test_main_window_does_not_import_the_settings_shell_at_module_level(self):
        tree = ast.parse(
            MAIN_WINDOW_CONTROLLER.read_text(encoding="utf-8"),
            filename=str(MAIN_WINDOW_CONTROLLER),
        )
        module_level_imports = {
            node.module
            for node in tree.body
            if isinstance(node, ast.ImportFrom) and node.module
        }

        self.assertNotIn(SETTINGS_SHELL_MODULE, module_level_imports)

    def test_importing_the_shell_does_not_import_any_page(self):
        # Checked in a fresh interpreter because other tests in this suite
        # import page modules directly.
        script = (
            "import sys;"
            f"sys.path.insert(0, {str(REPOSITORY_ROOT)!r});"
            f"__import__({SETTINGS_SHELL_MODULE!r});"
            "print(len([m for m in sys.modules"
            " if 'settings.pages' in m]))"
        )
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            check=False,
            cwd=REPOSITORY_ROOT,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip().splitlines()[-1], "0")


if __name__ == "__main__":
    unittest.main()
