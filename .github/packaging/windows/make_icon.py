"""Rasterize the ZapZap SVG into a multi-resolution Windows ICO.

PyInstaller and Inno Setup both need a real ``.ico`` on Windows, and the
repository only ships the scalable ``share/icons/com.rtosta.zapzap.svg``.
PyQt6 is already a build dependency, so Qt rasterizes each frame while this
script assembles the ICO container: Qt's own ICO writer keeps only a single
frame, which would leave Explorer and the taskbar downscaling a 256px image.

Frames are stored as PNG, which every Windows version since Vista reads.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QSize, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

# Explorer picks from these; 256 is required for the extra-large view.
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def render_png(renderer: QSvgRenderer, size: int) -> bytes:
    image = QImage(QSize(size, size), QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter)
    painter.end()

    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise SystemExit(f"failed to encode {size}px frame as PNG")
    buffer.close()
    return bytes(data)


def build_ico(frames: dict[int, bytes]) -> bytes:
    sizes = sorted(frames)
    header = struct.pack("<HHH", 0, 1, len(sizes))  # reserved, type=icon, count

    # Image data starts after the header and one 16-byte directory entry each.
    offset = len(header) + 16 * len(sizes)
    directory = bytearray()
    payload = bytearray()

    for size in sizes:
        data = frames[size]
        directory += struct.pack(
            "<BBBBHHII",
            0 if size >= 256 else size,  # width, 0 means 256
            0 if size >= 256 else size,  # height, 0 means 256
            0,  # palette colours, 0 for truecolour
            0,  # reserved
            1,  # colour planes
            32,  # bits per pixel
            len(data),
            offset,
        )
        payload += data
        offset += len(data)

    return bytes(header + directory + payload)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: make_icon.py <input.svg> <output.ico>", file=sys.stderr)
        return 2

    svg_path = Path(argv[1])
    ico_path = Path(argv[2])
    if not svg_path.is_file():
        raise SystemExit(f"SVG not found: {svg_path}")

    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        raise SystemExit(f"invalid SVG: {svg_path}")

    frames = {size: render_png(renderer, size) for size in ICO_SIZES}

    ico_path.parent.mkdir(parents=True, exist_ok=True)
    ico_path.write_bytes(build_ico(frames))

    print(
        f"icon written: {ico_path} "
        f"({len(ICO_SIZES)} frames, {ico_path.stat().st_size} bytes)"
    )
    return 0


if __name__ == "__main__":
    # QSvgRenderer painting onto a QImage needs no QGuiApplication.
    raise SystemExit(main(sys.argv))
