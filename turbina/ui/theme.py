"""Tema escuro do Turbina."""

from __future__ import annotations

from string import Template

from .. import paths

COLORS = {
    "bg": "#0E1016", "side": "#12141C", "surface": "#161922", "card": "#1A1E29", "hover": "#232838",
    "border": "#282E3F", "text": "#E8EBF4", "muted": "#8D95AA", "accent": "#4C8DFF",
    "accent_hover": "#66A0FF", "accent_soft": "#1F2D4D", "accent2": "#22D3EE", "success": "#34D399",
    "warning": "#FBBF24", "danger": "#F87171",
}

_CHECK_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 17 17">'
              '<path d="M4 9l3 3 6-7" fill="none" stroke="#fff" stroke-width="2.2" '
              'stroke-linecap="round" stroke-linejoin="round"/></svg>')

_QSS = Template("""
* { font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 13px; color: $text; outline: 0; }
QMainWindow, QDialog, QMessageBox { background: $bg; }
QWidget#page, QWidget#scrollBody { background: $bg; }
QToolTip { background: $card; border: 1px solid $border; padding: 6px; }

QFrame#sidebar { background: $side; border-right: 1px solid $border; }
QLabel#brand { font-size: 22px; font-weight: 700; }
QLabel#creator { color: $accent2; font-size: 12px; }
QLabel#pageTitle { font-size: 24px; font-weight: 700; }
QLabel[muted="true"] { color: $muted; }
QLabel#section { font-size: 15px; font-weight: 600; color: $accent2; padding-top: 10px; }
QLabel#cardTitle { font-size: 15px; font-weight: 600; }
QLabel#rowTitle { font-weight: 600; }
QLabel#warning { color: $warning; font-size: 12px; }
QLabel#banner { background: #33290F; border: 1px solid #6B5416; border-radius: 8px; padding: 9px 12px; }

QFrame#card, QFrame#row { background: $card; border: 1px solid $border; border-radius: 10px; }
QFrame#row:hover { border-color: #3D5A99; }

QPushButton { background: $hover; border: 1px solid $border; border-radius: 8px; padding: 7px 14px; }
QPushButton:hover { border-color: $accent; }
QPushButton:pressed { background: $accent_soft; }
QPushButton:disabled { color: $muted; background: $surface; border-color: $border; }
QPushButton[kind="primary"] { background: $accent; border-color: $accent; color: white; font-weight: 600; }
QPushButton[kind="primary"]:hover { background: $accent_hover; }
QPushButton[kind="primary"]:disabled { background: $accent_soft; color: $muted; }
QPushButton[kind="danger"] { color: $danger; }
QPushButton[kind="danger"]:hover { border-color: $danger; }
QPushButton[kind="link"] { background: transparent; border: 0; color: $accent; padding: 2px 6px; }
QPushButton[kind="link"]:hover { color: $accent2; }
QPushButton#nav { text-align: left; background: transparent; border: 0; padding: 8px 12px; color: $muted; }
QPushButton#nav:hover { background: $hover; color: $text; }
QPushButton#nav:checked { background: $accent_soft; color: $text; font-weight: 600; }

QLineEdit, QComboBox { background: $surface; border: 1px solid $border; border-radius: 8px; padding: 6px 10px; }
QLineEdit:focus, QComboBox:focus { border-color: $accent; }
QComboBox::drop-down { border: 0; width: 22px; }
QComboBox QAbstractItemView { background: $card; border: 1px solid $border;
    selection-background-color: $accent_soft; }
QListWidget { background: $surface; border: 1px solid $border; border-radius: 10px; padding: 4px; }
QListWidget::item { padding: 7px; border-radius: 6px; }
QListWidget::item:selected { background: $accent_soft; }

QCheckBox { spacing: 8px; background: transparent; }
QCheckBox::indicator { width: 17px; height: 17px; border-radius: 5px; border: 1px solid #4A5270;
    background: $surface; }
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url("$check"); }
QCheckBox::indicator:disabled { background: $hover; }

QScrollArea { border: 0; background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QScrollBar::handle { background: #333A4F; border-radius: 4px; min-height: 30px; min-width: 30px; margin: 1px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }

QPlainTextEdit { background: #0A0C11; border: 1px solid $border; border-radius: 8px;
    font-family: "Cascadia Mono", "Consolas"; font-size: 12px; }
QProgressBar { background: $surface; border: 0; border-radius: 3px; max-height: 6px; min-height: 6px; }
QProgressBar::chunk { background: $accent; border-radius: 3px; }
QSplitter::handle { background: $border; height: 1px; }

QLabel[badge] { border-radius: 8px; padding: 1px 8px; font-size: 11px; font-weight: 600; }
QLabel[badge="success"] { color: $success; background: #12302A; }
QLabel[badge="warning"] { color: $warning; background: #33290F; }
QLabel[badge="danger"] { color: $danger; background: #3A1D22; }
QLabel[badge="info"] { color: $accent_hover; background: $accent_soft; }
QLabel[badge="neutral"] { color: $muted; background: $hover; }
""")


def stylesheet() -> str:
    check = paths.data_dir() / "check.svg"
    check.write_text(_CHECK_SVG, encoding="utf-8")
    return _QSS.substitute(COLORS, check=check.as_posix())
