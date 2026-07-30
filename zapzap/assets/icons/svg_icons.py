"""Shared SVG rasterization for the inline icon factories.

``TrayIcon``, ``UserIcon`` and ``SystemIcon`` all turn an inline SVG string
into a fixed-size ``QIcon``. The tray icon and every account badge are rebuilt
whenever an unread count changes, which happens on each WhatsApp title update,
and parsing the SVG is over 90% of the cost of building the icon. Caching the
parsed render keeps only the cheap pixmap wrapper on that path.

Only the ``QImage`` is cached. Unlike ``QPixmap`` it does not depend on a live
``QGuiApplication``, so the cache is safe to hold for the whole process and
safe to release at interpreter shutdown. Each call still returns a fresh
``QIcon``, so callers keep the ownership they had before.
"""

from __future__ import annotations

from collections import OrderedDict

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon, QImage, QPixmap


ICON_SIZE = QSize(128, 128)

# The tray and the account badges cycle through a small set of unread counts,
# so this bound holds every icon a session realistically renders while capping
# worst-case memory.
_MAX_ENTRIES = 128

_renders: OrderedDict[str, QImage] = OrderedDict()


def rasterize(svg: str) -> QImage:
    """Return the rendered ``svg``, parsing it only on the first request."""
    cached = _renders.get(svg)
    if cached is not None:
        _renders.move_to_end(svg)
        return cached

    render = QImage.fromData(bytearray(svg, encoding="utf-8"), "SVG")
    _renders[svg] = render
    if len(_renders) > _MAX_ENTRIES:
        _renders.popitem(last=False)
    return render


def build_icon(svg: str) -> QIcon:
    """Build a fixed-size ``QIcon`` from an inline ``svg`` string."""
    return QIcon(QPixmap.fromImage(rasterize(svg)).scaled(ICON_SIZE))


def cached_render_count() -> int:
    """Return how many distinct SVG strings are currently cached."""
    return len(_renders)


def clear_cache() -> None:
    """Drop every cached render."""
    _renders.clear()
