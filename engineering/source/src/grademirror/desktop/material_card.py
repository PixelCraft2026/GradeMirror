"""Import targets and compact material rows for the photo workspace."""
from pathlib import Path

from PySide6.QtCore import Qt, QEvent, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QLinearGradient, QRadialGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QSizePolicy, QToolButton, QVBoxLayout)

from .i18n import tr, render
from .language import manager, set_text, text_widget
from .sidebar_widgets import DisclosureButton


class ImageDrop:
    """Qt drops for source builds. The portable build uses ExplorerFileDrop."""
    def _file(self, event):
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if self.drop_enabled and len(urls) == 1 and urls[0].isLocalFile():
            path = urls[0].toLocalFile()
            if Path(path).suffix.lower() in self.suffixes:
                return path
        return None

    def dragEnterEvent(self, event):
        if self._file(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        path = self._file(event)
        if path:
            self.imageDropped.emit(path)
            event.acceptProposedAction()
        else:
            event.ignore()


def landscape(painter, area, warm):
    """The same illustrated landscape in two grades, confined to the import buttons."""
    sky, horizon, sun, far, mid, near, shore = (
        ('#705b76', '#ffba78', '#ffedbb', '#bd7370', '#844d5c', '#492f42', '#292232')
        if warm else
        ('#405777', '#b7d5e4', '#e8f5ff', '#7796ac', '#526f8c', '#324967', '#1c3049')
    )
    painter.save()
    painter.setClipRect(area, Qt.IntersectClip)
    painter.translate(area.topLeft())
    painter.scale(area.width() / 420, area.height() / 152)
    painter.setPen(Qt.NoPen)
    sky_gradient = QLinearGradient(0, 0, 0, 110)
    sky_gradient.setColorAt(0, QColor(sky))
    sky_gradient.setColorAt(1, QColor(horizon))
    painter.fillRect(QRectF(0, 0, 420, 110), sky_gradient)
    light = QRadialGradient(261, 63, 116)
    glow = QColor(sun)
    for radius, opacity in ((0, 158), (0.26, 64), (1, 0)):
        glow.setAlpha(opacity)
        light.setColorAt(radius, glow)
    painter.fillRect(QRectF(0, 0, 420, 110), light)
    # The disc stays circular as the tiles resize.
    painter.setBrush(QColor(sun))
    painter.drawEllipse(QPointF(261, 63), 19, 19 * area.width() * 152 / (area.height() * 420))
    for x, y, length in ((22,32,67), (52,35,56), (186,49,40), (291,37,48), (299,39,21)):
        painter.fillRect(QRectF(x, y, length, 1), QColor(255, 250, 240, 60))

    # Small silhouettes provide a second scale against the distant ridges.
    painter.setPen(QPen(QColor(40, 38, 49, 157), 1.1, Qt.SolidLine, Qt.RoundCap))
    painter.setBrush(Qt.NoBrush)
    for x, y, span in ((181, 38, 5), (193, 34, 3.5), (202, 39, 2.2)):
        bird = QPainterPath(QPointF(x-span, y-1))
        bird.quadTo(x-1, y, x, y+1.8)
        bird.quadTo(x+1, y-0.5, x+span, y-2)
        painter.drawPath(bird)
    painter.setPen(Qt.NoPen)

    def ridge(color, points, bottom=111):
        polygon = QPolygonF([QPointF(x, y) for x, y in points])
        polygon.append(QPointF(421, bottom))
        polygon.append(QPointF(-1, bottom))
        painter.setBrush(QColor(color))
        painter.drawPolygon(polygon)

    ridge(far, [(-1,80),(35,48),(48,56),(62,50),(86,70),(122,59),(151,74),
                (166,69),(201,87),(227,76),(250,87),(284,71),(298,73),(326,53),
                (354,66),(380,45),(401,60),(421,54)])
    ridge(mid, [(-1,54),(26,66),(53,72),(87,54),(105,58),(134,42),(149,54),
                (158,55),(195,83),(223,91),(239,96),(276,87),(317,73),(346,79),
                (390,54),(421,47)])
    ridge(near, [(-1,70),(22,76),(54,81),(94,95),(115,96),(144,88),(179,96),
                 (204,101),(241,106),(285,94),(318,87),(334,86),(373,70),(421,61)])
    water = QLinearGradient(0, 110, 0, 152)
    water.setColorAt(0, QColor(horizon))
    water.setColorAt(1, QColor(mid))
    painter.fillRect(QRectF(0,110,420,42), water)
    glint = QColor(sun)
    for i in range(55):
        y = (i * 17) % 41
        x = 261 + ((i * 11) % 27 - 13) * (0.46 + y / 27)
        width = 1.6 + (i * 19 % 13)
        glint.setAlpha(115 + (i * 37) % 140)
        painter.fillRect(QRectF(x-width/2, 110+y, width, 1.1), glint)
    for x, y, length in ((68,127,72),(150,118,36),(198,138,47),(283,121,32),(226,148,57)):
        painter.fillRect(QRectF(x,y,length,1), QColor(255, 255, 255, 76))
    ridge(shore, [(-1,82),(34,94),(68,100),(108,110),(168,115),(137,118),
                  (88,120),(73,129),(106,137),(178,152),(336,152),(368,137),
                  (420,130)], 154)
    ridge(shore, [(-1,154),(257,154),(345,125),(308,120),(362,111),(421,94)],154)
    trees = QPainterPath()
    trees.setFillRule(Qt.WindingFill)
    for x, foot, size in ((4,90,27),(15,94,42),(27,100,18),(39,101,32),(51,105,14),
                          (60,104,17),(77,111,12),(91,112,9),(393,113,20),
                          (404,108,31),(417,106,41),(383,113,15),(369,116,9)):
        trees.addRect(QRectF(x-0.65,foot-size,1.3,size+1))
        for level in range(4):
            y = foot-size + size * 0.18 * level
            span = size * (0.065+0.035*level)
            trees.moveTo(x, y)
            trees.lineTo(x+span, y+size*0.33)
            trees.lineTo(x, y+size*0.28)
            trees.lineTo(x-span, y+size*0.33)
            trees.closeSubpath()
    painter.fillPath(trees, QColor(shore))
    painter.restore()


class ImportButton(ImageDrop, QPushButton):
    imageDropped = Signal(str)

    def __init__(self, role, suffixes):
        super().__init__()
        self.role = role
        self.suffixes = suffixes
        self.drop_enabled = True
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(170)
        self.setMaximumHeight(236)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        title = tr('选择原图') if role == 'source' else tr('选择调色参考')
        caption = tr('保留原始尺寸与细节') if role == 'source' else tr('匹配这张照片的色彩')
        set_text(self, title, 'setAccessibleName')
        set_text(self, caption, 'setAccessibleDescription')
        box = QVBoxLayout(self)
        box.setContentsMargins(20, 0, 20, 13)
        box.setSpacing(3)
        box.addStretch()
        for text, name in ((title, 'importTitle'), (caption, 'importHint')):
            label = text_widget(QLabel, text)
            label.setObjectName(name)
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            box.addWidget(label)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 12, 12)
        active = self.isEnabled() and (self.underMouse() or self.hasFocus())
        painter.fillPath(shape, QColor('#2d3034' if active else '#222427'))
        painter.setClipPath(shape)
        landscape(painter, QRectF(0, 0, self.width(), self.height()-76), self.role == 'reference')
        if self.isDown() or not self.isEnabled():
            painter.fillPath(shape, QColor(0, 0, 0, 65))
        painter.setClipping(False)
        painter.setPen(QPen(QColor('#f6ca8b' if active else '#373a3f'), 2 if active else 1))
        painter.drawPath(shape)
        center = QPointF(self.width()-39, self.height()-38)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor('#f6ca8b' if active else '#383b40'))
        painter.drawEllipse(center, 17, 17)
        painter.setPen(QPen(QColor('#1b1917' if active else '#f1f2f3'), 1.6, Qt.SolidLine, Qt.RoundCap))
        for delta in (QPointF(6,0), QPointF(0,6)):
            painter.drawLine(center-delta, center+delta)
        painter.end()


class MaterialCard(ImageDrop, QFrame):
    viewRequested = Signal(str)
    imageDropped = Signal(str)

    def __init__(self, role, suffixes):
        super().__init__()
        self.role = role
        self.suffixes = frozenset(suffixes)
        self.drop_enabled = True
        self._thumbnail_key = None
        self.setObjectName('material')
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.view_button = QToolButton()
        self.view_button.setObjectName('materialView')
        self.view_button.setFixedHeight(76)
        self.view_button.setMinimumWidth(0)
        self.view_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.view_button.clicked.connect(lambda: self.viewRequested.emit(self.role))
        set_text(self.view_button, tr('查看原图') if role == 'source' else tr('查看调色参考'), 'setAccessibleName')
        contents = QHBoxLayout(self.view_button)
        contents.setContentsMargins(7, 6, 6, 6)
        contents.setSpacing(11)
        self.thumbnail = QLabel()
        self.thumbnail.setObjectName('thumbnail')
        self.thumbnail.setFixedSize(54, 62)
        self.thumbnail.setAlignment(Qt.AlignCenter)
        self.thumbnail.setAttribute(Qt.WA_TransparentForMouseEvents)
        contents.addWidget(self.thumbnail)
        text = QVBoxLayout()
        text.setSpacing(1)
        self.title = text_widget(QLabel, tr('原图') if role == 'source' else tr('调色参考'))
        self.title.setObjectName('section')
        self.name = QLabel()
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.name.setTextFormat(Qt.PlainText)
        self.name.installEventFilter(self)
        self.dimensions = QLabel()
        self.dimensions.setObjectName('muted')
        for label in (self.title, self.name, self.dimensions):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            text.addWidget(label)
        contents.addLayout(text, 1)
        row.addWidget(self.view_button, 1)
        tools = QVBoxLayout()
        tools.setSpacing(2)
        self.replace_button = QPushButton()
        self.replace_button.setObjectName('replace')
        self.details_toggle = DisclosureButton('')
        self.details_toggle.setObjectName('showPath')
        set_text(self.details_toggle, tr('完整路径'), 'setToolTip')
        set_text(self.details_toggle, tr('完整路径'), 'setAccessibleName')
        for button in (self.replace_button, self.details_toggle):
            button.setFixedSize(32, 32)
            tools.addWidget(button)
        row.addLayout(tools)
        layout.addLayout(row)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setObjectName('warning')
        self.error.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.error.hide()
        self.path_edit = QLineEdit()
        self.path_edit.setReadOnly(True)
        set_text(self.path_edit, tr('原图完整路径') if role == 'source' else tr('参考完整路径'), 'setAccessibleName')
        self.path_edit.hide()
        self.path_edit.textChanged.connect(self._path_changed)
        self.details_toggle.toggled.connect(self.path_edit.setVisible)
        layout.addWidget(self.error)
        layout.addWidget(self.path_edit)
        self._path_changed('')
        manager().changed.connect(self._elide)

    def _path_changed(self, path):
        self._filename = Path(path).name if path else tr('尚未选择')
        set_text(self.path_edit, path, 'setToolTip')
        set_text(self.view_button, (path + tr('\n单看素材；不更换输入')) if path else tr('请选择照片或拖入这里'), 'setToolTip')
        self.details_toggle.setEnabled(bool(path))
        if not path:
            self.details_toggle.setChecked(False)
        self._elide()

    def _elide(self):
        self.name.setText(self.name.fontMetrics().elidedText(
            render(self._filename), Qt.ElideMiddle, max(1, self.name.width())))

    def eventFilter(self, watched, event):
        if watched is self.name and event.type() == QEvent.Resize:
            self._elide()
        return super().eventFilter(watched, event)

    def set_preview(self, image, grid=None):
        if image is None or image.isNull():
            if self._thumbnail_key is not None:
                self._thumbnail_key = None
                self.thumbnail.clear()
            self.thumbnail.setText('+')
        else:
            dpr = self.devicePixelRatioF()
            key = image.cacheKey(), dpr, self.thumbnail.size()
            if key != self._thumbnail_key:
                self._thumbnail_key = key
                size = self.thumbnail.size() * dpr
                thumb = QPixmap.fromImage(image.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                thumb.setDevicePixelRatio(dpr)
                self.thumbnail.setPixmap(thumb)
        if grid and type(grid.get('width')) is int and type(grid.get('height')) is int:
            self.dimensions.setText(f"{grid['width']} × {grid['height']}")
        else:
            self.dimensions.clear()

    def set_error(self, text):
        set_text(self.error, text)
        self.error.setVisible(bool(text))
