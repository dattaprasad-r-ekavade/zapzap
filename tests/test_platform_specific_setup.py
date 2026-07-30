"""Tests that the Linux-only rendering workarounds stay on Linux.

``SetupManager`` used to probe ``/sys/class/drm`` and export the GBM and AT-SPI
variables on every platform. These tests pin both the environment it builds and
the switches the performance page offers, on Linux and elsewhere.
"""

import os
import unittest
from unittest.mock import patch

from qt_test_case import QtTestCase

from zapzap.core.config.settings_manager import SettingsManager
from zapzap.core.environment import setup_manager as setup_manager_module
from zapzap.core.environment.setup_manager import SetupManager
from zapzap.features.settings.pages.performance_experimental.controller import (
    PerformanceExperimentalSettingsController,
)
from zapzap.features.settings.pages.performance_experimental.model import (
    PerformanceExperimentalSettingsModel,
)


LINUX_ENVIRONMENT_VARIABLES = (
    "QTWEBENGINE_FORCE_USE_GBM",
    "QT_LINUX_ACCESSIBILITY_ALWAYS_ON",
    "QT_ACCESSIBILITY",
)


class SetupManagerPlatformTests(unittest.TestCase):
    """The workarounds are enabled in settings; only the platform differs."""

    ENABLED_SETTINGS = {
        "performance/force_gbm": True,
        "performance/disable_accessibility": True,
        "performance/auto_gpu_workaround": True,
    }

    def _apply(self, is_linux):
        probes = []

        def record(name, result):
            def probe(*_args, **_kwargs):
                probes.append(name)
                return result
            return probe

        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(setup_manager_module, "IS_LINUX", is_linux),
            patch.object(
                setup_manager_module,
                "preferred_render_node",
                record("preferred_render_node", None),
            ),
            patch.object(
                setup_manager_module,
                "has_headless_secondary_gpu",
                record("has_headless_secondary_gpu", False),
            ),
            patch(
                "zapzap.core.environment.setup_manager."
                "DictionariesManager.get_path",
                return_value="/tmp/dictionaries",
            ),
            patch.object(
                SettingsManager,
                "get",
                side_effect=lambda key, default=None: self.ENABLED_SETTINGS.get(
                    key, default
                ),
            ),
        ):
            SetupManager.apply()
            return dict(os.environ), probes

    def test_linux_still_exports_the_workarounds(self):
        environment, probes = self._apply(is_linux=True)

        self.assertEqual(environment["QTWEBENGINE_FORCE_USE_GBM"], "1")
        self.assertEqual(
            environment["QT_LINUX_ACCESSIBILITY_ALWAYS_ON"], "0"
        )
        self.assertEqual(environment["QT_ACCESSIBILITY"], "0")
        self.assertEqual(
            probes, ["preferred_render_node", "has_headless_secondary_gpu"]
        )

    def test_other_platforms_skip_the_workarounds(self):
        environment, probes = self._apply(is_linux=False)

        for variable in LINUX_ENVIRONMENT_VARIABLES:
            self.assertNotIn(variable, environment)
        self.assertEqual(probes, [])

    def test_chromium_flags_are_identical_on_both_platforms(self):
        linux_environment, _ = self._apply(is_linux=True)
        other_environment, _ = self._apply(is_linux=False)

        self.assertEqual(
            linux_environment["QTWEBENGINE_CHROMIUM_FLAGS"],
            other_environment["QTWEBENGINE_CHROMIUM_FLAGS"],
        )

    def test_dictionaries_and_scaling_are_set_on_both_platforms(self):
        for is_linux in (True, False):
            with self.subTest(is_linux=is_linux):
                environment, _ = self._apply(is_linux)

                self.assertEqual(
                    environment["QTWEBENGINE_DICTIONARIES_PATH"],
                    "/tmp/dictionaries",
                )
                self.assertIn("QT_SCALE_FACTOR", environment)


class PerformancePageRowVisibilityTests(QtTestCase):
    LINUX_ONLY_ROWS = (
        "auto_gpu_workaround_row",
        "force_gbm_row",
        "disable_accessibility_row",
    )
    PORTABLE_ROWS = (
        "in_process_gpu_row",
        "disable_gpu_row",
        "disable_gpu_vsync_row",
        "software_rendering_row",
        "software_video_decoding_row",
    )

    def _page(self, is_linux):
        with patch.object(
            PerformanceExperimentalSettingsModel,
            "is_linux",
            return_value=is_linux,
        ):
            page = PerformanceExperimentalSettingsController()
        self.addCleanup(page.deleteLater)
        return page

    def test_linux_shows_every_row(self):
        page = self._page(is_linux=True)

        for name in self.LINUX_ONLY_ROWS + self.PORTABLE_ROWS:
            with self.subTest(row=name):
                self.assertTrue(getattr(page, name).isVisibleTo(page))

    def test_other_platforms_hide_only_the_linux_rows(self):
        page = self._page(is_linux=False)

        for name in self.LINUX_ONLY_ROWS:
            with self.subTest(hidden=name):
                self.assertFalse(getattr(page, name).isVisibleTo(page))

        for name in self.PORTABLE_ROWS:
            with self.subTest(shown=name):
                self.assertTrue(getattr(page, name).isVisibleTo(page))

    def test_hidden_rows_still_reflect_persisted_values(self):
        # The switches remain bound to their settings so a profile shared with
        # a Linux install is neither reset nor misreported.
        page = self._page(is_linux=False)

        for name in ("auto_gpu_workaround", "force_gbm",
                     "disable_accessibility"):
            with self.subTest(setting=name):
                self.assertEqual(
                    getattr(page, name).isChecked(),
                    page.model.get_boolean_setting(name),
                )


if __name__ == "__main__":
    unittest.main()
