"""Small Qt controls used in the workspace and export sheet."""
from datetime import datetime
from heapq import nlargest
import os
from pathlib import Path

from PySide6.QtCore import QRegularExpression, QSize, Qt
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy,
                               QSlider, QStyle, QStyleOptionSlider, QToolButton, QVBoxLayout)

from .branding import action_icon
from .i18n import tr
from .language import set_text, text_widget


class DisclosureButton(QToolButton):
    def __init__(self, text):
        super().__init__()
        self.setObjectName('disclosure')
        set_text(self, text)
        self.setCheckable(True)
        self.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if text else Qt.ToolButtonIconOnly)
        self.setIconSize(QSize(14, 14))
        self.toggled.connect(self._update_icon)
        self._update_icon(False)

    def _update_icon(self, expanded):
        self.setIcon(action_icon('chevron-down' if expanded else 'chevron-right'))


class StrengthEdit(QLineEdit):
    """Show the slider's percentage directly. Commit edits only on Enter or focus loss."""
    def __init__(self, slider):
        super().__init__()
        self.slider = slider
        self._select_on_release = False
        self.setObjectName('strengthPercent')
        self.setAlignment(Qt.AlignCenter)
        self.setFixedWidth(max(72, self.fontMetrics().horizontalAdvance('100%') + 22))
        self.setInputMethodHints(Qt.ImhDigitsOnly)
        self.setValidator(QRegularExpressionValidator(
            QRegularExpression(r'(?:(?:0|[1-9][0-9]?|100)%?)?'), self))
        slider.valueChanged.connect(self._display)
        self._display(slider.value())

    def value(self):
        return self.slider.value()

    def _display(self, value):
        self.setText(str(value) if self.hasFocus() else f'{value}%')

    def _commit(self, step=0):
        digits = self.text().removesuffix('%')
        value = int(digits) if digits and self.hasAcceptableInput() else self.value()
        self.slider.setValue(value + step)
        self._display(self.value())

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._select_on_release = event.reason() == Qt.MouseFocusReason
        self.setText(str(self.value()))
        self.selectAll()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if self._select_on_release and event.button() == Qt.LeftButton and not self.hasSelectedText():
            self.selectAll()
        self._select_on_release = False

    def focusOutEvent(self, event):
        self._commit()
        super().focusOutEvent(event)
        self.setText(f'{self.value()}%')

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            self._display(self.value())
            self.clearFocus()
        elif key in (Qt.Key_Return, Qt.Key_Enter):
            self.clearFocus()
        elif key in (Qt.Key_Up, Qt.Key_Down):
            self._commit(1 if key == Qt.Key_Up else -1)
            self.selectAll()
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event):
        if self.hasFocus() and event.angleDelta().y():
            self._commit(1 if event.angleDelta().y() > 0 else -1)
            self.selectAll()
            event.accept()
        else:
            event.ignore()


class ValueSlider(QSlider):
    """Jump directly to a clicked value and continue dragging from there."""
    def __init__(self, minimum, maximum):
        super().__init__(Qt.Horizontal)
        self.setRange(minimum, maximum)
        self.setValue(maximum)
        self.setFixedHeight(24)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
            if not handle.contains(event.position().toPoint()):
                span = self.width() - handle.width()
                self.setValue(QStyle.sliderValueFromPosition(
                    self.minimum(), self.maximum(), round(event.position().x() - handle.width()/2),
                    max(1, span), opt.upsideDown))
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setValue(self.maximum())
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)


def recent_projects(folder):
    """List local project folders only. Opening still uses the normal project checks."""
    def candidates():
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    if not entry.name.casefold().endswith('.grademirror'):
                        continue
                    try:
                        if not entry.is_dir(follow_symlinks=False) or entry.is_junction():
                            continue
                        project = Path(entry.path)
                        if (project/'project.json').is_file():
                            yield entry.stat(follow_symlinks=False).st_mtime, project
                    except OSError:
                        continue
        except OSError:
            return

    return nlargest(3, candidates())


class RecentRow(QPushButton):
    def __init__(self, path, modified):
        super().__init__()
        self.setObjectName('recentRow')
        self.setToolTip(str(path))
        self.setAccessibleName(path.stem)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(42)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 0, 12, 0)
        row.setSpacing(12)
        icon = QLabel()
        icon.setPixmap(action_icon('open').pixmap(QSize(17, 17), self.devicePixelRatioF()))
        caption = QLabel()
        caption.setTextFormat(Qt.PlainText)
        caption.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.caption = caption
        date = QLabel(datetime.fromtimestamp(modified).strftime('%Y-%m-%d   %H:%M'))
        date.setObjectName('muted')
        for label in (icon, caption, date):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            row.addWidget(label, 1 if label is caption else 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.caption.setText(self.caption.fontMetrics().elidedText(
            self.accessibleName(), Qt.ElideMiddle, max(1, self.width()-216)))


class StartPage(QFrame):
    def __init__(self, window):
        from .material_card import ImportButton
        super().__init__()
        self.window = window
        self.setObjectName('start')
        middle = QFrame()
        middle.setMaximumWidth(884)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(32, 8, 32, 8)
        outer.addWidget(middle)
        box = QVBoxLayout(middle)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        box.addStretch(2)
        head = QHBoxLayout()
        title = text_widget(QLabel, tr('新建仿色'))
        title.setObjectName('startHeading')
        head.addWidget(title)
        head.addStretch()
        self.open_button = QPushButton()
        self.open_button.setObjectName('openProject')
        self.open_button.setCursor(Qt.PointingHandCursor)
        self.open_button.setIcon(action_icon('open'))
        set_text(self.open_button, tr('打开工程') + '    Ctrl+O')
        self.open_button.clicked.connect(window.commands.actions['open'].trigger)
        head.addWidget(self.open_button)
        box.addLayout(head)
        box.addSpacing(7)
        hint = text_widget(QLabel, tr('点击选择或拖入两张构图相同的照片，分辨率可以不同。'))
        hint.setObjectName('startHint')
        box.addWidget(hint)
        box.addSpacing(22)
        pair = QHBoxLayout()
        pair.setSpacing(20)
        self.tiles = {}
        for role in ('source', 'reference'):
            tile = ImportButton(role, window._image_suffixes)
            tile.clicked.connect(window.commands.actions[role].trigger)
            tile.imageDropped.connect(lambda path, role=role: window._accept_dropped_image(role, path))
            pair.addWidget(tile, 1)
            self.tiles[role] = tile
        box.addLayout(pair, 8)
        self.recent = QFrame()
        recent_box = QVBoxLayout(self.recent)
        recent_box.setContentsMargins(0, 27, 0, 0)
        recent_box.setSpacing(4)
        heading = text_widget(QLabel, tr('最近工程'))
        heading.setObjectName('section')
        recent_box.addWidget(heading)
        self.rows = QVBoxLayout()
        self.rows.setSpacing(0)
        recent_box.addLayout(self.rows)
        box.addWidget(self.recent)
        box.addStretch(3)

    def showEvent(self, event):
        super().showEvent(event)
        if event.spontaneous():
            return
        while self.rows.count():
            row = self.rows.takeAt(0).widget()
            row.hide()
            row.deleteLater()
        for modified, path in recent_projects(self.window.root / 'projects'):
            button = RecentRow(path, modified)
            button.clicked.connect(lambda checked=False, p=path: self._open(p))
            self.rows.addWidget(button)
        self.recent.setVisible(self.rows.count() > 0)

    def _open(self, path):
        if self.isEnabled() and not self.window.busy and self.window.project is None:
            self.window._open_project_path(path)
