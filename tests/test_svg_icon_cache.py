"""Tests for the shared SVG render cache behind the icon factories.

The tray icon and the account badges are rebuilt on every unread-count change,
so these tests assert that repeating a request reuses the parsed SVG while the
produced icons stay independent and unchanged in size.
"""

import unittest

from qt_test_case import QtTestCase

from zapzap.assets.icons import svg_icons
from zapzap.assets.icons.system_icon import SystemIcon
from zapzap.assets.icons.tray_icon import TrayIcon
from zapzap.assets.icons.user_icon import UserIcon


ICON_PIXELS = 128


class SvgRenderCacheTests(QtTestCase):
    def setUp(self):
        super().setUp()
        svg_icons.clear_cache()
        self.addCleanup(svg_icons.clear_cache)

    def test_identical_svg_is_parsed_once(self):
        first = svg_icons.rasterize("<svg viewBox='0 0 8 8'><rect width='8' height='8'/></svg>")
        second = svg_icons.rasterize("<svg viewBox='0 0 8 8'><rect width='8' height='8'/></svg>")

        self.assertIs(first, second)
        self.assertEqual(svg_icons.cached_render_count(), 1)

    def test_different_svg_produces_a_separate_render(self):
        svg_icons.rasterize("<svg viewBox='0 0 8 8'><rect width='8' height='8'/></svg>")
        svg_icons.rasterize("<svg viewBox='0 0 4 4'><rect width='4' height='4'/></svg>")

        self.assertEqual(svg_icons.cached_render_count(), 2)

    def test_cache_stays_bounded(self):
        for index in range(svg_icons._MAX_ENTRIES + 25):
            svg_icons.rasterize(
                f"<svg viewBox='0 0 8 8'><rect width='{index + 1}' height='8'/></svg>"
            )

        self.assertEqual(
            svg_icons.cached_render_count(), svg_icons._MAX_ENTRIES
        )

    def test_each_call_returns_an_independent_icon(self):
        # Callers hand the icon to widgets that may outlive one another, so a
        # shared QIcon instance must not leak out of the cache.
        first = svg_icons.build_icon("<svg viewBox='0 0 8 8'><rect width='8' height='8'/></svg>")
        second = svg_icons.build_icon("<svg viewBox='0 0 8 8'><rect width='8' height='8'/></svg>")

        self.assertIsNot(first, second)
        self.assertFalse(first.isNull())
        self.assertEqual(first.pixmap(ICON_PIXELS, ICON_PIXELS).width(),
                         ICON_PIXELS)


class IconFactoryCacheTests(QtTestCase):
    def setUp(self):
        super().setUp()
        svg_icons.clear_cache()
        self.addCleanup(svg_icons.clear_cache)

    def test_repeated_tray_icon_reuses_one_render_per_unread_count(self):
        for _ in range(5):
            for count in (0, 1, 12):
                TrayIcon.getIcon(TrayIcon.Type.Default, count)

        self.assertEqual(svg_icons.cached_render_count(), 3)

    def test_tray_icon_themes_do_not_share_a_render(self):
        for theme in TrayIcon.Type:
            TrayIcon.getIcon(theme, 1)

        self.assertEqual(
            svg_icons.cached_render_count(), len(list(TrayIcon.Type))
        )

    def test_repeated_user_icon_reuses_one_render_per_unread_count(self):
        for _ in range(5):
            for count in (0, 3):
                UserIcon.get_icon(
                    UserIcon.ICON_DEFAULT, UserIcon.Type.Default, count
                )

        self.assertEqual(svg_icons.cached_render_count(), 2)

    def test_accounts_with_different_colors_do_not_share_a_render(self):
        first = UserIcon.ICON_DEFAULT.replace("#209232", "rgb(1, 2, 3)")
        second = UserIcon.ICON_DEFAULT.replace("#209232", "rgb(4, 5, 6)")

        UserIcon.get_icon(first, UserIcon.Type.Default, 1)
        UserIcon.get_icon(second, UserIcon.Type.Default, 1)

        self.assertEqual(svg_icons.cached_render_count(), 2)

    def test_factories_keep_producing_usable_icons(self):
        icons = (
            TrayIcon.getIcon(TrayIcon.Type.Default, 7),
            TrayIcon.getIcon(TrayIcon.Type.SDark, 0),
            UserIcon.get_icon(
                UserIcon.ICON_DEFAULT, UserIcon.Type.Silence, 0
            ),
            SystemIcon.get_icon("new_chat", SystemIcon.Type.Dark),
        )

        for icon in icons:
            self.assertFalse(icon.isNull())
            pixmap = icon.pixmap(ICON_PIXELS, ICON_PIXELS)
            self.assertFalse(pixmap.isNull())
            self.assertEqual(pixmap.width(), ICON_PIXELS)
            self.assertEqual(pixmap.height(), ICON_PIXELS)

    def test_unknown_system_icon_still_raises(self):
        with self.assertRaises(ValueError):
            SystemIcon.get_icon("does_not_exist")


if __name__ == "__main__":
    unittest.main()
