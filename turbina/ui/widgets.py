"""Componentes reutilizáveis."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPointF, QRect, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from .theme import COLORS

_ICON_FONTS = ["Segoe Fluent Icons", "Segoe MDL2 Assets"]


def glyph_icon(char: str, color: str = COLORS["text"], size: int = 18) -> QIcon:
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    font = QFont()
    font.setFamilies(_ICON_FONTS)
    font.setPixelSize(size - 2)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, char)
    painter.end()
    return QIcon(pixmap)


def app_icon() -> QIcon:
    """Raio branco sobre um fundo em degradê (desenhado em código, sem arquivos)."""
    pixmap = QPixmap(256, 256)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    gradient = QLinearGradient(0, 0, 256, 256)
    gradient.setColorAt(0, QColor(COLORS["accent"]))
    gradient.setColorAt(1, QColor(COLORS["accent2"]))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(gradient)
    painter.drawRoundedRect(QRectF(8, 8, 240, 240), 56, 56)
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in (
        (146, 36), (68, 144), (120, 144), (102, 220), (188, 104), (134, 104))]))
    painter.end()
    return QIcon(pixmap)


def button(text: str, on_click=None, kind: str = "", icon: str = "", tooltip: str = "") -> QPushButton:
    widget = QPushButton(text)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    if kind:
        widget.setProperty("kind", kind)
    if icon:
        widget.setIcon(glyph_icon(icon, "#FFFFFF" if kind == "primary" else COLORS["text"]))
    if tooltip:
        widget.setToolTip(tooltip)
    if on_click:
        # O sinal `clicked` envia um bool que não interessa aos callbacks.
        widget.clicked.connect(lambda _=False: on_click())
    return widget


def label(text: str = "", name: str = "", muted: bool = False, wrap: bool = True) -> QLabel:
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    if name:
        widget.setObjectName(name)
    if muted:
        widget.setProperty("muted", True)
    return widget


def set_badge(widget: QLabel, text: str, tone: str) -> None:
    widget.setText(text)
    widget.setProperty("badge", tone)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.setVisible(bool(text))


def badge(text: str, tone: str = "neutral") -> QLabel:
    widget = QLabel(text)
    widget.setProperty("badge", tone)
    return widget


def hbox(*widgets, spacing: int = 8) -> QHBoxLayout:
    """Layout horizontal; `None` vira um espaço elástico."""
    layout = QHBoxLayout()
    layout.setSpacing(spacing)
    for widget in widgets:
        if widget is None:
            layout.addStretch()
        else:
            layout.addWidget(widget)
    return layout


class Card(QFrame):
    def __init__(self, title: str = ""):
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 14)
        if title:
            self.body.addWidget(label(title, "cardTitle"))


class Scroll(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("scrollBody")
        self.body = QVBoxLayout(content)
        self.body.setContentsMargins(0, 0, 8, 0)
        self.body.setSpacing(8)
        self.body.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(content)

    def add(self, widget: QWidget) -> None:
        self.body.addWidget(widget)

    def clear(self) -> None:
        while item := self.body.takeAt(0):
            if widget := item.widget():
                widget.hide()
                widget.deleteLater()


class Grid(QWidget):
    """Grade de N colunas que se reorganiza quando itens são filtrados."""

    def __init__(self, items: list[QWidget], columns: int = 2):
        super().__init__()
        self.items, self.columns = items, columns
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        for column in range(columns):
            self._layout.setColumnStretch(column, 1)
        self.show_only(items)

    def show_only(self, visible: list[QWidget]) -> None:
        for item in self.items:
            self._layout.removeWidget(item)
        for item in self.items:
            item.setVisible(item in visible)
        for index, item in enumerate(w for w in self.items if w in visible):
            self._layout.addWidget(item, index // self.columns, index % self.columns)
        self.setVisible(bool(visible))


class Row(QFrame):
    """Linha/cartão com título, descrição, selos e (opcionalmente) caixa de seleção."""

    def __init__(self, title: str, description: str = "", checkable: bool = True):
        super().__init__()
        self.setObjectName("row")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)
        self.check: QCheckBox | None = None
        if checkable:
            self.check = QCheckBox()
            layout.addWidget(self.check, 0, Qt.AlignmentFlag.AlignTop)
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        column = QVBoxLayout()
        column.setSpacing(3)
        self.title = label(title, "rowTitle")
        self.badges = QHBoxLayout()
        self.badges.setSpacing(6)
        head = QHBoxLayout()
        head.addWidget(self.title, 1)
        head.addLayout(self.badges)
        column.addLayout(head)
        self.description = label(description, muted=True)
        self.description.setVisible(bool(description))
        column.addWidget(self.description)
        self.lines = QVBoxLayout()
        self.lines.setSpacing(2)
        column.addLayout(self.lines)
        layout.addLayout(column, 1)
        self.side = QHBoxLayout()
        layout.addLayout(self.side)

    def add_badge(self, text: str, tone: str = "neutral") -> QLabel:
        widget = badge(text, tone)
        self.badges.addWidget(widget)
        widget.setVisible(bool(text))
        return widget

    def add_warning(self, text: str) -> None:
        self.lines.addWidget(label(f"⚠ {text}", "warning"))

    def add_side(self, widget: QWidget) -> None:
        self.side.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)

    @property
    def checked(self) -> bool:
        return bool(self.check and self.check.isChecked())

    def set_checked(self, value: bool) -> None:
        if self.check and self.check.isEnabled():
            self.check.setChecked(value)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.set_checked(not self.checked)
        super().mouseReleaseEvent(event)


class ScoreRing(QWidget):
    def __init__(self, size: int = 150):
        super().__init__()
        self.setFixedSize(size, size)
        self.score: float | None = None
        self._animation = QVariantAnimation(self, duration=700)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._advance)

    def _advance(self, value) -> None:
        self.score = value
        self.update()

    def set_score(self, score: int) -> None:
        self._animation.stop()
        self._animation.setStartValue(float(self.score or 0))
        self._animation.setEndValue(float(score))
        self._animation.start()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(10, 10, self.width() - 20, self.height() - 20)
        pen = QPen(QColor(COLORS["hover"]), 11)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(area, 0, 360 * 16)
        if self.score is not None:
            tone = "success" if self.score >= 80 else "warning" if self.score >= 55 else "danger"
            pen.setColor(QColor(COLORS[tone]))
            painter.setPen(pen)
            painter.drawArc(area, 90 * 16, -int(360 * 16 * self.score / 100))
        font = QFont("Segoe UI", 1)
        font.setPixelSize(40)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(COLORS["text"]))
        painter.drawText(area.adjusted(0, -10, 0, -10), Qt.AlignmentFlag.AlignCenter,
                         "…" if self.score is None else str(round(self.score)))
        font.setPixelSize(12)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(QColor(COLORS["muted"]))
        painter.drawText(area.adjusted(0, 36, 0, 36), Qt.AlignmentFlag.AlignCenter, "saúde do PC")


class Meter(Card):
    def __init__(self, title: str):
        super().__init__()
        self.value = label("—", "pageTitle", wrap=False)
        self.detail = label("", muted=True, wrap=False)
        self.bar = QProgressBar(textVisible=False, maximum=100)
        self.body.addWidget(label(title, muted=True))
        self.body.addWidget(self.value)
        self.body.addWidget(self.bar)
        self.body.addWidget(self.detail)

    def set(self, percent: int, detail: str) -> None:
        self.value.setText(f"{percent}%")
        self.bar.setValue(percent)
        self.detail.setText(detail)


class TextDialog(QDialog):
    def __init__(self, parent: QWidget, title: str, text: str):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(780, 480)
        layout = QVBoxLayout(self)
        view = QPlainTextEdit(text, readOnly=True)
        view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(view)
        layout.addLayout(hbox(
            None,
            button("Copiar", lambda: QApplication.clipboard().setText(text), icon="\uE8C8"),
            button("Fechar", self.accept, kind="primary"),
        ))


class Page(QWidget):
    title = ""
    subtitle = ""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setObjectName("page")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(26, 20, 20, 12)
        self.body.setSpacing(12)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(label(self.title, "pageTitle"))
        self.subtitle_label = label(self.subtitle, muted=True)
        titles.addWidget(self.subtitle_label)
        head = QHBoxLayout()
        head.addLayout(titles, 1)
        self.header_actions = QHBoxLayout()
        head.addLayout(self.header_actions)
        self.body.addLayout(head)

    def on_show(self) -> None:
        """Chamado sempre que a página é aberta."""
