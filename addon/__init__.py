"""Hitsuji Auto Audio — Zero-dependency automatic TTS audio add-on for Anki."""

from __future__ import annotations

from typing import Any, Optional

_tools_action: Optional[Any] = None


def refresh_ui_language() -> None:
    """Update persistent main-window menu text after language setting changes."""
    if _tools_action is not None:
        from .i18n import tr

        _tools_action.setText(tr("menu.settings"))


def _init_addon() -> None:
    global _tools_action
    try:
        from aqt import mw
        from aqt.qt import QAction
    except ImportError:
        # Allow pure-Python submodules (engines, text_cleaner, i18n, etc.) to be
        # imported outside Anki for unit tests and CLI checks.
        return

    if mw is None:
        return

    from .browser_batch import register_browser_hooks
    from .editor_hooks import register_editor_hooks
    from .i18n import tr
    from .settings_dialog import open_settings_dialog

    register_editor_hooks()
    register_browser_hooks()

    mw.addonManager.setConfigAction(__name__, open_settings_dialog)
    _tools_action = QAction(tr("menu.settings"), mw)
    _tools_action.triggered.connect(open_settings_dialog)
    mw.form.menuTools.addAction(_tools_action)


_init_addon()
