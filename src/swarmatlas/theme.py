from __future__ import annotations

import sys
from typing import Any


PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#202020",
        "surface": "#2C2C2C",
        "surface_alt": "#383838",
        "text": "#FFFFFF",
        "muted": "#C5C5C5",
        "line": "#454545",
        "accent": "#60CDFF",
        "accent_light": "#263D49",
        "grid": "#454545",
        "land": "#303030",
        "download": "#8CB4D8",
        "selection": "#263D49",
        "scroll": "#666666",
        "mica_window": "rgba(32, 32, 32, 0.72)",
        "mica_surface": "rgba(44, 44, 44, 0.92)",
        "mica_sidebar": "rgba(36, 36, 36, 0.78)",
        "map_style": "https://tiles.openfreemap.org/styles/dark",
        "accent_text": "#101010",
        "high_contrast": "false",
    },
    "light": {
        "bg": "#F3F3F3",
        "surface": "#FFFFFF",
        "surface_alt": "#F9F9F9",
        "text": "#1A1A1A",
        "muted": "#5D5D5D",
        "line": "#E5E5E5",
        "accent": "#0078D4",
        "accent_light": "#E5F1FB",
        "grid": "#E5E5E5",
        "land": "#ECECEC",
        "download": "#477BA8",
        "selection": "#DCEEFF",
        "scroll": "#B8B8B8",
        "mica_window": "rgba(243, 243, 243, 0.78)",
        "mica_surface": "rgba(255, 255, 255, 0.92)",
        "mica_sidebar": "rgba(248, 248, 248, 0.82)",
        "map_style": "https://tiles.openfreemap.org/styles/positron",
        "accent_text": "#FFFFFF",
        "high_contrast": "false",
    },
}


def system_theme() -> str:
    """Read the Windows app theme, preferring Qt's live color-scheme signal."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication

        if QGuiApplication.instance() is not None:
            scheme = QGuiApplication.styleHints().colorScheme()
            if scheme == Qt.ColorScheme.Dark:
                return "dark"
            if scheme == Qt.ColorScheme.Light:
                return "light"
    except (ImportError, AttributeError, RuntimeError):
        pass

    if sys.platform == "win32":
        try:
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if int(value) else "dark"
        except (OSError, ImportError, ValueError, TypeError):
            pass
    return "light"


def system_high_contrast() -> bool:
    """Detect Windows High Contrast using the documented SystemParametersInfo API."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        class HIGHCONTRASTW(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_uint),
                ("dwFlags", ctypes.c_uint),
                ("lpszDefaultScheme", ctypes.c_wchar_p),
            ]

        value = HIGHCONTRASTW()
        value.cbSize = ctypes.sizeof(value)
        if not ctypes.windll.user32.SystemParametersInfoW(
            0x0042, value.cbSize, ctypes.byref(value), 0
        ):
            return False
        return bool(value.dwFlags & 0x00000001)
    except (AttributeError, OSError, TypeError, ValueError):
        return False


def _system_accent(theme: str) -> tuple[str, str] | None:
    try:
        from PySide6.QtGui import QGuiApplication, QPalette

        if QGuiApplication.instance() is None:
            return None
        color = QGuiApplication.palette().color(QPalette.ColorRole.Highlight)
        if not color.isValid() or color.alpha() == 0:
            return None
        accent = color.name().upper()
        if accent in {"#000000", "#FFFFFF"}:
            return None
        text = "#101010" if color.lightness() > 150 else "#FFFFFF"
        return accent, text
    except (ImportError, AttributeError, RuntimeError):
        return None


def get_palette(theme: str) -> dict[str, str]:
    """Return Fluent 2 tokens, using the active Windows accent/high-contrast palette."""
    resolved = theme if theme in PALETTES else "dark"
    palette = dict(PALETTES[resolved])

    if system_high_contrast():
        try:
            from PySide6.QtGui import QGuiApplication, QPalette

            if QGuiApplication.instance() is not None:
                native = QGuiApplication.palette()
                role = lambda item: native.color(item).name().upper()
                palette.update({
                    "bg": role(QPalette.ColorRole.Window),
                    "surface": role(QPalette.ColorRole.Base),
                    "surface_alt": role(QPalette.ColorRole.Button),
                    "text": role(QPalette.ColorRole.WindowText),
                    "muted": role(QPalette.ColorRole.WindowText),
                    "line": role(QPalette.ColorRole.WindowText),
                    "accent": role(QPalette.ColorRole.Highlight),
                    "accent_light": role(QPalette.ColorRole.Highlight),
                    "selection": role(QPalette.ColorRole.Highlight),
                    "scroll": role(QPalette.ColorRole.WindowText),
                    "accent_text": role(QPalette.ColorRole.HighlightedText),
                    "high_contrast": "true",
                    "mica_window": role(QPalette.ColorRole.Window),
                    "mica_surface": role(QPalette.ColorRole.Base),
                    "mica_sidebar": role(QPalette.ColorRole.Window),
                    "map_style": (
                        "https://tiles.openfreemap.org/styles/dark"
                        if resolved == "dark"
                        else "https://tiles.openfreemap.org/styles/positron"
                    ),
                })
        except (ImportError, AttributeError, RuntimeError):
            palette["high_contrast"] = "true"
        return palette

    accent = _system_accent(resolved)
    if accent is not None:
        palette["accent"], palette["accent_text"] = accent
        try:
            from PySide6.QtGui import QColor

            color = QColor(palette["accent"])
            mix = QColor("#000000" if resolved == "dark" else "#FFFFFF")
            ratio = 0.16
            blended = QColor(
                round(color.red() * (1 - ratio) + mix.red() * ratio),
                round(color.green() * (1 - ratio) + mix.green() * ratio),
                round(color.blue() * (1 - ratio) + mix.blue() * ratio),
            )
            palette["accent_light"] = blended.name().upper()
            palette["selection"] = palette["accent_light"]
        except (ImportError, AttributeError, RuntimeError):
            pass
    return palette


def system_language() -> str:
    if sys.platform == "win32":
        try:
            import ctypes

            language_id = int(ctypes.windll.kernel32.GetUserDefaultUILanguage())
            primary_language = language_id & 0x03FF
            if primary_language == 0x19:  # LANG_RUSSIAN
                return "ru"
            if primary_language == 0x09:  # LANG_ENGLISH
                return "en"
        except (AttributeError, OSError, TypeError, ValueError):
            pass

    try:
        from PySide6.QtCore import QLocale

        name = QLocale.system().name().lower()
    except (ImportError, AttributeError):
        import locale

        name = (locale.getlocale()[0] or "").lower()
    return "ru" if name.startswith("ru") else "en"


def resolve_theme(preference: str) -> str:
    return system_theme() if preference == "system" else (
        preference if preference in {"dark", "light"} else "dark"
    )


def resolve_language(preference: str) -> str:
    return system_language() if preference == "system" else (
        preference if preference in {"ru", "en"} else "en"
    )


def apply_windows_mica(window: Any, dark: bool) -> bool:
    """Apply or clear the Windows 11 Mica backdrop according to system settings."""
    if sys.platform != "win32":
        return False

    try:
        import ctypes
        import winreg
        from ctypes import wintypes

        if sys.getwindowsversion().build < 22621:
            return False

        backdrop_enabled = not system_high_contrast()
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            ) as key:
                transparency, _ = winreg.QueryValueEx(key, "EnableTransparency")
            backdrop_enabled = backdrop_enabled and int(transparency) != 0
        except (OSError, ValueError, TypeError):
            pass

        dwmapi = ctypes.WinDLL("dwmapi")
        hwnd = wintypes.HWND(int(window.winId()))
        dwmapi.DwmSetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
        ]
        dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long

        dark_value = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(dark_value), ctypes.sizeof(dark_value)
        )
        # DWMSBT_MAINWINDOW=2; DWMSBT_NONE=1 clears an earlier Mica backdrop.
        backdrop_value = ctypes.c_int(2 if backdrop_enabled else 1)
        result = dwmapi.DwmSetWindowAttribute(
            hwnd, 38, ctypes.byref(backdrop_value), ctypes.sizeof(backdrop_value)
        )
        return backdrop_enabled and result == 0
    except Exception:
        return False
