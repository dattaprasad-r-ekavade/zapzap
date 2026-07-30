"""Controller for the settings shell."""

from dataclasses import dataclass, field
from functools import partial
from gettext import gettext as _
from importlib import import_module

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PyQt6.QtWidgets import QApplication, QWidget

from zapzap import __donationPage__

from zapzap.features.settings.shell.settings_view import SettingsView

_PAGES_PACKAGE = "zapzap.features.settings.pages"


@dataclass
class _PageEntry:
    """A sidebar entry and the page controller it builds on demand."""

    package: str
    controller: str
    button: QWidget
    widget: QWidget = field(default=None)


class SettingsController(SettingsView):
    """Coordinates settings navigation and shell actions."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.entries: list[_PageEntry] = []
        self._register_pages()
        self._setup_signals()
        self._select_default_page()

    def __del__(self):
        """Destrói o widget e limpa recursos."""

    def _pages(self):
        """Return settings pages with labels translated at runtime.

        Each controller is named rather than imported so that opening the
        window does not build the whole settings tree. A page is imported and
        constructed the first time its sidebar entry is selected, which keeps
        the eleven page packages out of the application's startup imports.
        """
        return [
            ("accounts", "AccountsSettingsController", _("Accounts")),
            ("appearance", "AppearanceSettingsController", _("Appearance")),
            ("notifications", "NotificationsSettingsController",
             _("Notifications")),
            ("permissions", "PermissionsSettingsController", _("Permissions")),
            ("system_startup", "SystemStartupSettingsController",
             _("System and startup")),
            ("language_downloads", "LanguageDownloadSettingsController",
             _("Language and Download")),
            ("network_privacy", "NetworkPrivacySettingsController",
             _("Privacy and Network")),
            ("advanced_customizations",
             "AdvancedCustomizationsSettingsController",
             _("Advanced Customizations")),
            ("performance_experimental",
             "PerformanceExperimentalSettingsController",
             _("Performance experimental")),
            ("debugging", "DebuggingSettingsController", _("Debugging")),
            ("about", "AboutSettingsController", _("About")),
        ]

    def _register_pages(self):
        for position, (package, controller, label) in enumerate(self._pages()):
            self.entries.append(
                _PageEntry(
                    package=package,
                    controller=controller,
                    button=self.add_navigation_item(label),
                )
            )
            self.entries[-1].button.clicked.connect(
                partial(self.select_page, position)
            )
        self.finish_sidebar()

    def _setup_signals(self):
        """Conecta os sinais dos botões gerais."""
        window = QApplication.instance().getWindow()
        self.btn_quit.clicked.connect(window.closeEvent)
        self.sidebar.btn_close.clicked.connect(window.close_settings)
        self.close_shortcut = QShortcut(QKeySequence("Escape"), self)
        self.close_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.close_shortcut.activated.connect(window.close_settings)
        self.btn_donate.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(__donationPage__))
        )

    def select_page(self, position: int):
        """Show the page at ``position``, building it on first selection."""
        if not 0 <= position < len(self.entries):
            return None

        entry = self.entries[position]
        if entry.widget is None:
            module = import_module(
                f"{_PAGES_PACKAGE}.{entry.package}.controller"
            )
            entry.widget = getattr(module, entry.controller)()
            self.add_page(entry.widget)

        self._reset_button_styles()
        self.set_current_page(entry.widget)
        entry.button.setEnabled(False)
        return entry.widget

    def current_page_position(self) -> int:
        """Return the sidebar position of the visible page, or ``-1``.

        Callers use this instead of the stacked-widget index because pages are
        added in selection order, not in sidebar order.
        """
        current = self.pages.currentWidget()
        for position, entry in enumerate(self.entries):
            if entry.widget is not None and entry.widget is current:
                return position
        return -1

    def _reset_button_styles(self):
        """Reativa todos os botões."""
        for entry in self.entries:
            entry.button.setEnabled(True)

    def _select_default_page(self):
        """Seleciona a primeira página como padrão."""
        self.select_page(0)

    def open_about(self):
        """Abre a página Ajuda"""
        self.select_page(len(self.entries) - 1)
