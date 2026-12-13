"""Full-resolution export settings and destination."""
import ctypes
from pathlib import Path
import re

from PySide6.QtCore import Qt, QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout)

from .branding import action_icon
from .i18n import tr
from .mode_switch import ModeSwitch
from .sidebar_widgets import ValueSlider


class QualityEdit(QLineEdit):
    """A single, visible text field. The slider holds the committed integer."""
    def __init__(self, slider):
        super().__init__()
        self.slider = slider
        self.setObjectName("jpegQuality")
        self.setAccessibleName(tr("JPEG 质量"))
        self.setAlignment(Qt.AlignCenter)
        self.setFixedWidth(62)
        self.setInputMethodHints(Qt.ImhDigitsOnly)
        # Allow a temporarily empty field during replacement. Do not accept
        # placeholder zeroes or numbers outside the encoder's 1..100 range.
        self.setValidator(QRegularExpressionValidator(
            QRegularExpression(r"(?:[1-9][0-9]?|100)?"), self))
        self.textEdited.connect(self._edited)
        self.editingFinished.connect(self._restore)
        slider.valueChanged.connect(self._display)
        self._restore()

    def _display(self, value):
        self.setPlaceholderText(str(value))
        if self.text() != str(value):
            self.setText(str(value))

    def _edited(self, text):
        if text:
            self.slider.setValue(int(text))

    def _restore(self):
        self._display(self.slider.value())

    def focusOutEvent(self, event):
        self._restore()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down):
            self.slider.setValue(self.slider.value() + (1 if event.key() == Qt.Key_Up else -1))
            self._restore()
            self.selectAll()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event):
        if self.hasFocus() and event.angleDelta().y():
            self.slider.setValue(self.slider.value() + (1 if event.angleDelta().y() > 0 else -1))
            self._restore()
            event.accept()
        else:
            event.ignore()


class ExportDialog(QDialog):
    def __init__(self, parent, destination, source_suffix, hdr, previous=None, *, export_now=True):
        super().__init__(parent)
        self.setWindowTitle(tr("导出图片") if export_now else tr("导出设置"))
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setMinimumWidth(530)
        self.setObjectName("exportDialog")
        self.setStyleSheet("""
            QDialog#exportDialog { background:#202225; }
            QLabel#exportTitle { color:#F5F5F5; font-size:18px; font-weight:600; }
            QDialog#exportDialog QPushButton#primary { min-width:78px; min-height:22px; }
            QLineEdit#jpegQuality { color:#F7F7F8; font-weight:600; padding:4px 5px; }
            QDialog#exportDialog QLineEdit[invalid="true"] { border-color:#FFAC9E; }
        """)
        self.source_suffix = source_suffix.lower()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        title = QHBoxLayout()
        heading = QLabel(tr("保存到"))
        heading.setObjectName("exportTitle")
        title.addWidget(heading)
        grid = getattr(parent, "_source_grid", None)
        if grid:
            dimensions = QLabel(tr("原尺寸  {0} × {1}", grid["width"], grid["height"]))
            dimensions.setObjectName("muted")
            title.addWidget(dimensions, 0, Qt.AlignRight | Qt.AlignVCenter)
        layout.addLayout(title)
        target = Path(destination)
        self.path = QLineEdit(target.name)
        self.path.setAccessibleName(tr("文件名"))
        self.path.setPlaceholderText(tr("文件名"))
        self.path.textChanged.connect(self._path_changed)
        self.path.textEdited.connect(self._split_pasted_path)
        self.path.setToolTip(self.path.text())
        self.folder = QLineEdit(str(target.parent))
        self.folder.setMinimumWidth(275)
        self.folder.setAccessibleName(tr("文件夹"))
        self.folder.setToolTip(self.folder.text())
        self.folder.textChanged.connect(self._path_changed)
        browse = QPushButton(action_icon("open"), tr("浏览…"))
        browse.setAutoDefault(False)
        browse.clicked.connect(self.browse)
        location = QHBoxLayout()
        location.setSpacing(8)
        location.addWidget(self.folder, 1)
        location.addWidget(browse)
        paths = QFormLayout()
        paths.setHorizontalSpacing(24)
        paths.setVerticalSpacing(10)
        paths.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        paths.addRow(tr("文件名"), self.path)
        paths.addRow(tr("文件夹"), location)
        layout.addLayout(paths)
        self.error = QLabel()
        self.error.setObjectName("warning")
        self.error.setWordWrap(True)
        self.error.hide()
        layout.addWidget(self.error)
        rule = QFrame()
        rule.setObjectName("divider")
        rule.setFixedHeight(1)
        layout.addWidget(rule)
        self.form = QFormLayout()
        self.form.setHorizontalSpacing(24)
        self.form.setVerticalSpacing(12)
        self.form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.mode = ModeSwitch(("hdr", "sdr") if hdr else ("sdr",))
        if hdr:
            self.mode.setItemText(0, tr("HDR · 保留高光"))
            self.mode.setItemText(1, tr("SDR · 标准"))
            self.form.addRow(tr("动态范围"), self.mode)
        else:
            self.mode.setParent(self)
            self.mode.hide()
        self.format = QComboBox()
        self.format.setAccessibleName(tr("文件格式"))
        self.form.addRow(tr("文件格式"), self.format)
        self.slider = ValueSlider(1, 100)
        self.slider.setAccessibleName(tr("JPEG 质量"))
        self.slider.setToolTip(tr("双击滑块恢复 100"))
        self.slider.setValue((previous or {}).get("quality", 100))
        self.quality = QualityEdit(self.slider)
        self.quality_row = QFrame()
        row = QHBoxLayout(self.quality_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(14)
        row.addWidget(self.slider, 1)
        row.addWidget(self.quality)
        self.form.addRow(tr("JPEG 质量"), self.quality_row)
        label_width = max(form.itemAt(i, QFormLayout.LabelRole).widget().sizeHint().width()
                          for form in (paths, self.form) for i in range(form.rowCount()))
        for form in (paths, self.form):
            for i in range(form.rowCount()):
                form.itemAt(i, QFormLayout.LabelRole).widget().setMinimumWidth(label_width)
        layout.addLayout(self.form)
        self.description = QLabel()
        self.description.setObjectName("muted")
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        primary = buttons.button(QDialogButtonBox.Save)
        primary.setObjectName("primary")
        primary.setText(tr("导出") if export_now else tr("应用设置"))
        primary.setDefault(True)
        buttons.button(QDialogButtonBox.Cancel).setText(tr("取消"))
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        if previous:
            self.mode.setCurrentIndex(self.mode.findData(previous["range"]))
        self.mode.currentIndexChanged.connect(self.formats)
        self.format.currentIndexChanged.connect(self.update_format)
        self.formats(previous=previous)
        if QApplication.platformName() == "windows":
            dark = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(int(self.winId())), 20, ctypes.byref(dark), 4)

    def showEvent(self, event):
        super().showEvent(event)
        self.path.setFocus()
        self._select_name()

    def _select_name(self):
        value = self.path.text()
        path = Path(value)
        if path.stem and value.endswith(path.name):
            # Qt positions count UTF-16 units, including surrogate pairs.
            offset = len(value[:-len(path.name)].encode("utf-16-le")) // 2
            self.path.setSelection(offset, len(path.stem.encode("utf-16-le")) // 2)

    def destination(self):
        return Path(self.folder.text().strip()) / self.path.text().strip()

    def _split_pasted_path(self, value):
        full = Path(value.strip())
        if full.is_absolute() and full.name:
            self.folder.setText(str(full.parent))
            self.path.setText(full.name)

    def _path_changed(self, value):
        self.sender().setToolTip(value)
        if not self.error.isHidden():
            self.error.hide()
            self._mark_invalid(False)

    def _mark_invalid(self, invalid):
        self.path.setProperty("invalid", invalid)
        self.path.style().unpolish(self.path)
        self.path.style().polish(self.path)
        self.path.update()

    def formats(self, *_args, previous=None):
        self.format.blockSignals(True)
        self.format.clear()
        if self.mode.currentData() == "hdr":
            self.format.addItem(tr("Ultra HDR JPEG（增益图）"), "jpeg")
        else:
            self.format.addItem(tr("原图格式（{0}）", self.source_suffix[1:].upper()), "source")
            if self.source_suffix not in (".jpg", ".jpeg"):
                self.format.addItem("JPEG", "jpeg")
        if previous and self.format.findData(previous["format"]) >= 0:
            self.format.setCurrentIndex(self.format.findData(previous["format"]))
        self.format.blockSignals(False)
        self.update_format()

    def _suffix(self):
        return ".jpg" if self.format.currentData() == "jpeg" else self.source_suffix

    def _extensions(self):
        suffix = self._suffix()
        return ({".jpg", ".jpeg"} if suffix in (".jpg", ".jpeg") else
                {".tif", ".tiff"} if suffix in (".tif", ".tiff") else {suffix})

    def update_format(self):
        suffix = self._suffix()
        value = self.path.text().strip()
        if value and Path(value).name and Path(value).suffix.lower() not in self._extensions():
            self.path.setText(str(Path(value).with_suffix(suffix)))
        self.form.setRowVisible(self.quality_row, suffix in (".jpg", ".jpeg"))
        self.description.setText(
            tr("兼容的屏幕可显示 HDR 高光，其他屏幕显示 SDR 版本。")
            if self.mode.currentData() == "hdr" else
            tr("使用标准动态范围，不写入 HDR 增益图。") if self.mode.findData("hdr") >= 0 else
            tr("按原图尺寸导出，保留原始文件。"))
        if self.isVisible():
            self.adjustSize()

    def browse(self):
        suffix = self._suffix()
        path = self.parent()._file_dialog("export", tr("导出图片"), str(self.destination()),
                                          tr('{0} 图片 (*{1})', suffix[1:].upper(), suffix))
        if path:
            self.folder.setText(str(Path(path).parent))
            self.path.setText(Path(path).name)
            if not Path(path).suffix:
                self.update_format()

    def validate(self):
        path = self.destination()
        try:
            valid = (path.name == self.path.text().strip() and path.is_absolute()
                     and not re.search(r'[<>:"/\\|?*\x00-\x1f]', path.name)
                     and path.suffix.lower() in self._extensions()
                     and path.parent.is_dir() and not path.is_reserved())
            exists = valid and path.exists()
        except (OSError, ValueError):
            valid = False
        if not valid:
            message = tr("请选择已有文件夹，并使用所选格式的扩展名。")
        elif exists:
            message = tr("目标文件已存在，请使用新的文件名。")
        else:
            self.accept()
            return
        self.error.setText(message)
        self.error.show()
        self._mark_invalid(True)
        self.path.setFocus()
        self._select_name()

    def options(self):
        return dict(format=self.format.currentData(), range=self.mode.currentData(),
                    quality=self.slider.value())
