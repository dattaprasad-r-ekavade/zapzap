"""Tests for the Windows build script, installer script and icon generation.

The Windows artifacts can only be produced on a Windows runner, so these tests
protect the contract between the three pieces instead: the PyInstaller mode
that keeps cold start fast, the defines the installer requires, and the icon
converter, which does run on any platform.
"""

import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
WINDOWS_PACKAGING = REPOSITORY_ROOT / ".github" / "packaging" / "windows"
BUILD_SCRIPT = WINDOWS_PACKAGING / "build.ps1"
INSTALLER_SCRIPT = WINDOWS_PACKAGING / "installer.iss"
ICON_SCRIPT = WINDOWS_PACKAGING / "make_icon.py"
WORKFLOW = REPOSITORY_ROOT / ".github" / "workflows" / "build-windows.yml"
APPLICATION_SVG = REPOSITORY_ROOT / "share" / "icons" / "com.rtosta.zapzap.svg"


class WindowsBuildModeTests(unittest.TestCase):
    """The bundle must stay in onedir mode."""

    def setUp(self):
        self.build_script = BUILD_SCRIPT.read_text(encoding="utf-8")

    def test_bundles_in_onedir_mode(self):
        # onefile unpacks the whole QtWebEngine payload into a new temporary
        # directory on every launch, which dominates cold start on Windows.
        self.assertIn('"--onedir"', self.build_script)
        self.assertNotIn("--onefile", self.build_script)

    def test_builds_installer_and_portable_archive(self):
        self.assertIn("ISCC.exe", self.build_script)
        self.assertIn("installer.iss", self.build_script)
        self.assertIn("-portable.zip", self.build_script)

    def test_generates_the_icon_before_bundling(self):
        icon_position = self.build_script.index("make_icon.py")
        bundle_position = self.build_script.index("python -m PyInstaller")
        self.assertLess(icon_position, bundle_position)


class WindowsInstallerContractTests(unittest.TestCase):
    """Every define the installer requires must be supplied by the build."""

    def setUp(self):
        self.installer = INSTALLER_SCRIPT.read_text(encoding="utf-8")
        self.build_script = BUILD_SCRIPT.read_text(encoding="utf-8")

    def test_build_script_supplies_every_required_define(self):
        required = set(re.findall(r"#ifndef\s+(\w+)", self.installer))
        supplied = set(re.findall(r'"/D(\w+)=', self.build_script))

        self.assertTrue(required, "installer.iss declares no required defines")
        self.assertEqual(required, supplied)

    def test_installs_per_user_without_elevation(self):
        self.assertIn("PrivilegesRequired=lowest", self.installer)

    def test_keeps_a_stable_application_id_for_upgrades(self):
        # A changed AppId turns an upgrade into a second parallel install.
        self.assertIn(
            "AppId={{8F3C6A2E-7B41-4C9D-9E52-1A6D0B7F3C84}", self.installer
        )

    def test_removes_the_autostart_entry_on_uninstall_only(self):
        run_key = next(
            line
            for line in self.installer.splitlines()
            if "CurrentVersion\\Run" in line and line.startswith("Root:")
        )
        self.assertIn("uninsdeletevalue", run_key)
        self.assertIn("dontcreatekey", run_key)
        # deletevalue would drop the user's autostart choice on every upgrade.
        self.assertNotIn(" deletevalue", run_key)

    def test_closes_a_running_instance_before_replacing_files(self):
        self.assertIn("CloseApplications=yes", self.installer)


class WindowsWorkflowTests(unittest.TestCase):
    """The workflow must publish both artifacts the build produces."""

    def setUp(self):
        self.workflow = WORKFLOW.read_text(encoding="utf-8")

    def test_publishes_installer_and_portable_archive(self):
        self.assertIn("dist/ZapZap-*-windows-x86_64.exe", self.workflow)
        self.assertIn(
            "dist/ZapZap-*-windows-x86_64-portable.zip", self.workflow
        )

    def test_fails_when_an_artifact_is_missing(self):
        self.assertIn("if-no-files-found: error", self.workflow)
        self.assertIn("fail_on_unmatched_files: true", self.workflow)


class WindowsIconTests(unittest.TestCase):
    """The generated .ico must be a real multi-resolution icon."""

    EXPECTED_SIZES = (16, 24, 32, 48, 64, 128, 256)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._directory = tempfile.TemporaryDirectory()
        cls.icon_path = Path(cls._directory.name) / "zapzap.ico"
        cls.result = subprocess.run(
            [sys.executable, str(ICON_SCRIPT),
             str(APPLICATION_SVG), str(cls.icon_path)],
            capture_output=True,
            text=True,
            check=False,
            cwd=REPOSITORY_ROOT,
        )

    @classmethod
    def tearDownClass(cls):
        cls._directory.cleanup()
        super().tearDownClass()

    def test_conversion_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)
        self.assertTrue(self.icon_path.is_file())

    def test_contains_every_expected_resolution(self):
        data = self.icon_path.read_bytes()
        reserved, image_type, count = struct.unpack_from("<HHH", data, 0)

        self.assertEqual(reserved, 0)
        self.assertEqual(image_type, 1, "not an icon resource")
        self.assertEqual(count, len(self.EXPECTED_SIZES))

        sizes = []
        for index in range(count):
            width, height = struct.unpack_from("<BB", data, 6 + index * 16)
            # The ICO directory stores 256 as 0 because the field is one byte.
            sizes.append((width or 256, height or 256))

        self.assertEqual(
            sizes, [(size, size) for size in self.EXPECTED_SIZES]
        )

    def test_every_frame_is_a_decodable_image(self):
        from PyQt6.QtGui import QImageReader

        reader = QImageReader(str(self.icon_path))
        self.assertEqual(reader.imageCount(), len(self.EXPECTED_SIZES))

        for index, expected in enumerate(self.EXPECTED_SIZES):
            reader.jumpToImage(index)
            frame = reader.read()
            self.assertFalse(frame.isNull(), f"frame {expected} is empty")
            self.assertEqual(frame.width(), expected)
            self.assertEqual(frame.height(), expected)

    def test_rejects_a_missing_source(self):
        result = subprocess.run(
            [sys.executable, str(ICON_SCRIPT),
             str(APPLICATION_SVG.with_name("missing.svg")),
             str(self.icon_path.with_name("unused.ico"))],
            capture_output=True,
            text=True,
            check=False,
            cwd=REPOSITORY_ROOT,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SVG not found", result.stderr)


if __name__ == "__main__":
    unittest.main()
