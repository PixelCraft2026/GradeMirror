"""Dark photographic workspace; the controller owns all operation state."""

from .i18n import tr
from .language import set_text, text_widget, manager
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontDatabase
from pathlib import Path
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMenu, QProgressBar, QPushButton, QScrollArea,
    QSizePolicy, QSplitter, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget)

STYLE = """
QMainWindow, QWidget#workspace, QFrame#start { background:#151618; }
QWidget { background:transparent; color:#E8E9EA; font-family:'Segoe UI','Microsoft YaHei UI'; font-size:14px; }
QLabel#startHeading { font-size:26px; font-weight:600; color:#F5F5F5; }
QLabel#startHint { font-size:14px; color:#B2B6BD; }
QLabel#importTitle { font-size:17px; font-weight:600; color:#F2F3F4; }
QLabel#importHint { font-size:13px; color:#BFC2C6; }
QLabel#section { color:#EFF0F1; font-size:14px; font-weight:600; }
QLabel#eyebrow { color:#D8DBDE; font-size:13px; font-weight:600; }
QLabel#muted { color:#AEB2BA; font-size:12px; }
QLabel#warning { color:#FFAC9E; font-size:13px; }
QFrame#pane { background:#141517; border:0; }
QFrame#pane[dropActive="true"] { border:2px solid #F3CA90; }
QLabel#photo { background:#101112; color:#B7BBC1; font-size:15px; }
QFrame#rail, QScrollArea, QFrame#actionDock { background:#202225; border:0; }
QFrame#material { border:0; }
QLabel#thumbnail { background:#121315; border-radius:4px; font-size:22px; color:#AEB2BA; }
QFrame#divider { background:#35383C; }
QFrame#workspaceFooter { background:#1B1D1F; border-top:1px solid #313336; }
QLabel#currentStatus { color:#C5C8CD; font-size:13px; }
QPushButton { background:#2E3135; color:#E9EAED; border:1px solid #46494E; border-radius:6px; padding:6px 12px; min-height:20px; }
QPushButton:hover { background:#393D42; border-color:#5D6168; }
QPushButton:pressed { background:#26282C; }
QPushButton:focus, QToolButton:focus { border:1px solid #F3CA90; }
QPushButton:disabled { background:#26282B; color:#858A92; border-color:#35383C; }
QPushButton#openProject { font-size:13px; padding:6px 15px; }
QPushButton#recentRow { min-height:38px; background:transparent; border:1px solid transparent; border-bottom-color:#2D3034; padding:0; border-radius:0; }
QPushButton#recentRow:hover { background:#232529; border-radius:6px; }
QPushButton#recentRow:pressed { background:#2D3034; }
QPushButton#recentRow:focus { border:1px solid #F3CA90; border-radius:6px; }
QPushButton#primary { background:#F3CA90; border-color:#F3CA90; color:#221B12; min-height:28px; font-size:15px; font-weight:600; }
QPushButton#primary:hover { background:#FFD8A1; border-color:#FFD8A1; }
QPushButton#primary:pressed { background:#D7AA70; border-color:#D7AA70; }
QPushButton#primary:focus { border-color:#FFFBF6; }
QPushButton#primary:disabled { background:#393632; color:#B6ADA0; border-color:#49443C; }
QFrame#modeSwitch { background:#141618; border:1px solid #373A3E; border-radius:7px; }
QPushButton#modeOption { background:transparent; border:1px solid transparent; border-radius:4px; padding:2px 10px; color:#B8BCC2; }
QPushButton#modeOption:hover { background:#25272B; }
QPushButton#modeOption:checked { background:#383B40; color:#FFE1B6; border-color:#505359; font-weight:600; }
QPushButton#modeOption:focus { border-color:#F3CA90; }
QPushButton#modeOption:disabled { color:#858A92; }
QPushButton#quiet, QPushButton#replace, QToolButton#showPath, QToolButton#disclosure {
    background:transparent; border:1px solid transparent; border-radius:5px; color:#C2C6CC; padding:3px 5px; font-size:13px;
}
QPushButton#replace, QToolButton#showPath { padding:0; }
QPushButton#quiet:hover, QPushButton#replace:hover, QToolButton#showPath:hover, QToolButton#disclosure:hover { background:#34373C; color:#F7F7F7; }
QPushButton#quiet:focus, QPushButton#replace:focus, QToolButton#showPath:focus, QToolButton#disclosure:focus { border-color:#F3CA90; }
QPushButton#quiet:disabled, QToolButton#showPath:disabled { color:#868991; }
QToolBar#photoTools { background:transparent; border:0; spacing:4px; padding:0; }
QToolBar#photoTools QToolButton { background:transparent; border:1px solid transparent; border-radius:5px; color:#C2C6CC; padding:0 8px; font-size:13px; }
QToolBar#photoTools QToolButton:hover { background:#2C2F32; color:#F2F3F4; }
QToolBar#photoTools QToolButton:checked { background:#34363A; color:#FAFAFA; border-color:#45484C; }
QToolBar#photoTools QToolButton:pressed { background:#232528; }
QToolBar#photoTools QToolButton:focus { border-color:#F3CA90; }
QToolBar#photoTools QToolButton:disabled { color:#7E838B; background:transparent; border-color:transparent; }
QToolBar#photoTools QToolButton#hdrTool { border-color:#4D5055; font-size:12px; font-weight:600; padding:0 10px; }
QToolBar#photoTools QToolButton#hdrTool[display="hdr"] { background:#3E3426; color:#FFD594; border-color:#796243; }
QToolBar#photoTools QToolButton#hdrTool[display="failed"] { color:#FFAC9E; border-color:#855F57; }
QToolBar#photoTools QToolButton#hdrTool:hover { border-color:#D8B37B; }
QToolBar#photoTools::separator { background:#3B3D40; width:1px; margin:9px 6px; }
QToolBar#photoTools QToolButton#layoutTool, QToolBar#photoTools QToolButton#compareTool { padding-right:20px; }
QFrame#actionDock { border-top:1px solid #393B3F; }
QToolButton#materialView { background:#1A1C1E; border:1px solid #383B40; border-radius:7px; }
QToolButton#materialView:hover { background:#303236; border-color:#5D6168; }
QToolButton#materialView:focus { border-color:#F3CA90; }
QToolButton#materialView:disabled { background:#1C1D20; }
QLineEdit, QComboBox { background:#151719; color:#F0F0F1; border:1px solid #484C52; border-radius:5px; padding:6px 9px; min-height:20px; selection-background-color:#74532C; }
QLineEdit:focus, QComboBox:focus { border-color:#F3CA90; }
QLineEdit:disabled, QComboBox:disabled { color:#90949C; border-color:#373A3E; }
QComboBox::drop-down { border:0; width:28px; }
QComboBox QAbstractItemView { background:#242629; color:#F0F0F1; selection-background-color:#404349; outline:0; }
QComboBox QAbstractItemView::item { min-height:28px; }
QLineEdit#strengthPercent { font-weight:600; padding:4px 5px; }
QSlider::groove:horizontal { height:4px; background:#51555C; border-radius:2px; }
QSlider::sub-page:horizontal { background:#F3CA90; border-radius:2px; }
QSlider::handle:horizontal { background:#F6F3ED; border:1px solid #1B1D1F; width:14px; margin:-6px 0; border-radius:8px; }
QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus { background:#FFD292; border-color:#FFF8EF; }
QSlider::handle:horizontal:disabled { background:#72767D; }
QSlider::sub-page:horizontal:disabled { background:#64676B; }
QProgressBar { background:transparent; border:0; min-height:2px; max-height:2px; }
QProgressBar::chunk { background:#F3CA90; }
QTextEdit { background:#111315; border:1px solid #44484D; color:#C1C7D1; font-family:Consolas; font-size:12px; }
QScrollBar:vertical { background:transparent; width:8px; margin:0; }
QScrollBar::handle:vertical { background:#565960; border-radius:3px; min-height:28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QSplitter::handle { background:#34363A; }
QSplitter#photos::handle { background:#141517; }
QSplitter#photos::handle:hover { background:#51463B; }
QToolTip { background:#33363A; color:#F0F0F1; border:1px solid #56595E; padding:6px; }
"""


def label(text, name='muted'):
    item = text_widget(QLabel, text); item.setObjectName(name); item.setWordWrap(True)
    return item


def disclosure(layout, text):
    from .sidebar_widgets import DisclosureButton
    toggle = DisclosureButton(text)
    widget = QFrame(); widget.hide()
    toggle.toggled.connect(widget.setVisible)
    layout.addWidget(toggle); layout.addWidget(widget)
    return toggle, widget


class SettingsPanel(QFrame):
    """Keep primary actions in view even at the smallest supported height."""
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.compact = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = self.height() < 630
        if compact == self.compact:
            return
        self.compact = compact
        w = self.window
        rail = w.sidebar_scroll.widget().layout()
        rail.setContentsMargins(16, 8 if compact else 17, 16, 6 if compact else 14)
        rail.setSpacing(5 if compact else 10)
        dock = w.action_dock.layout()
        dock.setContentsMargins(16, 7 if compact else 14, 16, 9 if compact else 16)
        dock.setSpacing(6 if compact else 10)
        w.adjustments.layout().setSpacing(3 if compact else 8)
        w.output_panel.layout().setSpacing(3 if compact else 6)
        for card in w.materials.values():
            card.view_button.setFixedHeight(66 if compact else 76)
            card.thumbnail.setFixedSize(48 if compact else 54, 52 if compact else 62)
        w._update_photo_info()


class PhotoTools(QToolBar):
    """Keep the zoom, display and panel controls reachable on narrow windows."""
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.compact = False
        self.compare = None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = self.width() < 870
        if self.compact != compact and self.compare is not None:
            self.compact = compact
            self.update_choices()

    def add_choices(self, actions):
        self.expanded = QFrame()
        row = QHBoxLayout(self.expanded)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(3)
        menu = QMenu(self)
        for key in ('result-view', 'source-result-view', 'reference-result-view'):
            button = QToolButton()
            button.setDefaultAction(actions[key])
            row.addWidget(button)
            menu.addAction(actions[key])
        self.wide_action = self.addWidget(self.expanded)
        self.compare = QToolButton()
        self.compare.setObjectName('compareTool')
        self.compare.setMenu(menu)
        self.compare.setPopupMode(QToolButton.InstantPopup)
        self.compact_action = self.addWidget(self.compare)
        self.addAction(actions['return-view'])

    def update_choices(self):
        w = self.window
        choices = w.binding is not None and not w.display.temporary
        self.wide_action.setVisible(choices and not self.compact)
        self.compact_action.setVisible(choices and self.compact)
        if choices and self.compact:
            current = next((a for a in self.compare.menu().actions() if a.isChecked()), None)
            if current:
                self.compare.setText(current.text())
                self.compare.setAccessibleName(current.text())
        style = Qt.ToolButtonIconOnly if self.compact else Qt.ToolButtonTextBesideIcon
        w.fit_button.setToolButtonStyle(style)
        w.layout_button.setToolButtonStyle(style)


def divider(layout):
    line = QFrame()
    line.setObjectName('divider')
    line.setFixedHeight(1)
    layout.addWidget(line)


def build_workspace(w, PhotoPane):
    from .chrome import TitleBar, CHROME_STYLE
    from .commands import Commands
    from .material_card import MaterialCard
    from .sidebar_widgets import StartPage, StrengthEdit, ValueSlider
    from .branding import action_icon, ASSETS
    # Windows offscreen Qt may not enumerate system fonts. Reuse the installed
    # system faces, as the previous workspace did; no font package is installed.
    if not QFontDatabase.families():
        for name in ('segoeui.ttf','msyh.ttc'):
            path = Path('C:/Windows/Fonts') / name
            if path.is_file():QFontDatabase.addApplicationFont(str(path))
    set_text(w, tr('新的仿色 · GradeMirror'), 'setWindowTitle'); w.setMinimumSize(960, 600)
    screen = w.screen().availableGeometry()
    w.resize(min(1420, max(960, screen.width())), min(900, max(600, screen.height())))
    chevron = (ASSETS / 'icons/actions/chevron-down.svg').as_posix()
    w.setStyleSheet(STYLE + CHROME_STYLE + '''
        QComboBox::down-arrow { image:url("''' + chevron + '''"); width:12px; height:12px; }
        QToolBar#photoTools QToolButton::menu-indicator {
            image:url("''' + chevron + '''"); width:10px; height:10px;
            subcontrol-position:right center; right:6px;
        }
    ''')
    content = QWidget(); content.setObjectName('workspace'); w.setCentralWidget(content)
    outer = QVBoxLayout(content); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)
    w.workspace_splitter = QSplitter(Qt.Horizontal); w.workspace_splitter.setChildrenCollapsible(False)
    w.workspace_splitter.setHandleWidth(1)
    w.canvas = QWidget(); w.canvas.setMinimumWidth(0)
    canvas = QVBoxLayout(w.canvas); canvas.setContentsMargins(14, 7, 14, 9); canvas.setSpacing(6)
    w.toolbar = PhotoTools(w); w.toolbar.setObjectName('photoTools'); w.toolbar.setMovable(False)
    set_text(w.toolbar,tr('照片视图'),'setWindowTitle')
    w.toolbar.setIconSize(QSize(16,16))
    w.toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); w.toolbar.setMinimumHeight(40)
    canvas.addWidget(w.toolbar)
    w.photos = QSplitter(Qt.Horizontal); w.photos.setChildrenCollapsible(False); w.photos.setObjectName('photos'); w.photos.setHandleWidth(12)
    w.source_pane = PhotoPane(tr('原图'), tr('选择照片，或拖入这里'), drop_suffixes=w._image_suffixes,
                              prompt=tr('＋\n\n选择原图\n或将照片拖入这里'))
    w.reference_pane = PhotoPane(tr('调色参考'), tr('选择调色参考，或拖入这里'), drop_suffixes=w._image_suffixes,
                                 prompt=tr('＋\n\n选择调色参考\n或将照片拖入这里'))
    w.result_pane = PhotoPane(tr('仿色结果'), tr('完成后可调整强度并导出'))
    set_text(w.result_pane.photo, tr('结果将在这里显示'))
    for pane in (w.source_pane, w.reference_pane, w.result_pane):
        w.photos.addWidget(pane); pane.viewportResized.connect(w._native_view_resized)
    for pane in (w.source_pane, w.result_pane):
        pane.detailRequested.connect(w._inspect_at); pane.panStarted.connect(w._begin_pan)
        pane.panMoved.connect(lambda dx, dy, pane=pane: w._pan_detail(pane, dx, dy))
        pane.panFinished.connect(w._finish_pan)
    canvas.addWidget(w.photos, 1)
    # Keep the diagnostic value without duplicating each pane's size/zoom caption.
    w.zoom_label = label(tr('显示倍率 —')); w.zoom_label.setParent(w.canvas); w.zoom_label.hide()
    w.workspace_splitter.addWidget(w.canvas)
    w.sidebar = SettingsPanel(w)
    w.sidebar.setObjectName('rail')
    w.sidebar.setMinimumWidth(290)
    w.sidebar.setMaximumWidth(380)
    panel = QVBoxLayout(w.sidebar)
    panel.setContentsMargins(0,0,0,0)
    panel.setSpacing(0)
    rail = QFrame()
    rail.setObjectName('rail')
    rail_layout = QVBoxLayout(rail); rail_layout.setContentsMargins(16, 17, 16, 14); rail_layout.setSpacing(10)
    w.materials = {}
    for role in ('source', 'reference'):
        card = MaterialCard(role, w._image_suffixes); w.materials[role] = card; rail_layout.addWidget(card)
    w.source_edit, w.reference_edit = (w.materials[role].path_edit for role in ('source', 'reference'))
    w.source_browse, w.reference_browse = (w.materials[role].replace_button for role in ('source', 'reference'))
    for field in (w.source_edit, w.reference_edit): field.textChanged.connect(w._input_changed)
    w.reference_note = label(tr('参考图需与原图构图一致，分辨率可不同。'))
    rail_layout.addWidget(w.reference_note)
    divider(rail_layout)
    w.action_dock = QFrame()
    w.action_dock.setObjectName('actionDock')
    actions = QVBoxLayout(w.action_dock)
    actions.setContentsMargins(16,14,16,16)
    actions.setSpacing(10)
    w.new_panel = QFrame()
    form = QVBoxLayout(w.new_panel)
    form.setContentsMargins(0, 0, 0, 0); form.setSpacing(8)
    from .mode_switch import ModeSwitch
    w.mode_selector = ModeSwitch()
    set_text(w.mode_selector,tr('快速'),'setItemText',0);set_text(w.mode_selector,tr('精细'),'setItemText',1)
    set_text(w.mode_selector, tr('仿色模式'), 'setAccessibleName')
    form.addWidget(label(tr('仿色模式'), 'section'))
    form.addWidget(w.mode_selector)
    w.mode_description = label(tr('快速完成颜色迁移')); form.addWidget(w.mode_description)
    w.mode_selector.currentIndexChanged.connect(lambda: set_text(w.mode_description, tr('增加局部颜色校正，处理时间更长') if w.mode_selector.currentData() == 'fine' else tr('快速完成颜色迁移')))
    w.mode_selector.currentIndexChanged.connect(w._input_changed); rail_layout.addWidget(w.new_panel)
    w.process_button = text_widget(QPushButton, tr('导入原图…')); w.process_button.setObjectName('primary')
    w.load_button = text_widget(QPushButton, tr('恢复仿色结果')); w.load_button.setObjectName('primary')
    w.adjustments = QWidget(); adjust = QVBoxLayout(w.adjustments)
    adjust.setContentsMargins(0, 0, 0, 0); adjust.setSpacing(8)
    row = QHBoxLayout(); row.addWidget(label(tr('仿色强度'), 'section')); row.addStretch()
    w.slider = ValueSlider(0, 100)
    w.strength_spin = StrengthEdit(w.slider)
    set_text(w.strength_spin, tr('仿色强度百分比'), 'setAccessibleName')
    row.addWidget(w.strength_spin)
    adjust.addLayout(row)
    set_text(w.slider, tr('仿色强度'), 'setAccessibleName')
    set_text(w.slider, tr('单击或拖动调整强度，双击恢复 100%'), 'setToolTip')
    w.slider.valueChanged.connect(w._slider_changed); adjust.addWidget(w.slider)
    w.strength_label = label(tr('0%  原图'))
    w.strength_reset = text_widget(QPushButton, tr('100%  完整仿色'))
    w.strength_reset.setObjectName('quiet')
    set_text(w.strength_reset, tr('恢复 100%'), 'setAccessibleName')
    w.strength_reset.clicked.connect(lambda: w.slider.setValue(100))
    row = QHBoxLayout()
    row.addWidget(w.strength_label)
    row.addStretch()
    row.addWidget(w.strength_reset)
    adjust.addLayout(row)
    rail_layout.addWidget(w.adjustments)
    w.export_button = text_widget(QPushButton, tr('导出图片…')); w.export_button.setObjectName('primary')
    w.refine_button = text_widget(QPushButton, tr('继续精细处理…'))
    set_text(w.refine_button,tr('复用快速仿色参数，继续局部校正与细节处理；另存为精细工程。'),'setToolTip')
    rail_layout.addWidget(w.refine_button)
    rail_layout.addStretch(1)
    w.project_details_toggle, project_details = disclosure(rail_layout, tr('工程详情'))
    details = QVBoxLayout(project_details); details.setContentsMargins(0, 0, 0, 0); details.setSpacing(8)
    w.project_info = label(tr('工程尚未保存')); details.addWidget(w.project_info)
    w.destination_edit = QLineEdit(); set_text(w.destination_edit, tr('自动创建工程，或选择位置'), 'setPlaceholderText'); set_text(w.destination_edit, tr('新工程保存位置'), 'setAccessibleName')
    w.destination_browse = text_widget(QPushButton, tr('工程位置…')); details.addWidget(w.destination_edit); details.addWidget(w.destination_browse)
    w.project_edit = QLineEdit(); w.project_edit.setReadOnly(True); set_text(w.project_edit, tr('已保存工程完整路径'), 'setAccessibleName'); details.addWidget(w.project_edit)
    w.release_button = text_widget(QPushButton, tr('释放结果预览')); w.release_button.setObjectName('quiet'); details.addWidget(w.release_button)
    w.sidebar_scroll = QScrollArea()
    w.sidebar_scroll.setWidgetResizable(True)
    w.sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    w.sidebar_scroll.setWidget(rail)
    panel.addWidget(w.sidebar_scroll, 1)
    panel.addWidget(w.action_dock)
    w.output_panel = QFrame()
    output = QVBoxLayout(w.output_panel)
    output.setContentsMargins(0, 0, 0, 0)
    output.setSpacing(6)
    row = QHBoxLayout()
    row.addWidget(label(tr('导出设置'), 'section'))
    row.addStretch()
    w.export_browse = text_widget(QPushButton, tr('更改…'))
    w.export_browse.setObjectName('quiet')
    row.addWidget(w.export_browse)
    output.addLayout(row)
    w.export_summary = label('')
    output.addWidget(w.export_summary)
    w.export_details_toggle, export_details = disclosure(output, tr('导出位置'))
    detail = QVBoxLayout(export_details)
    detail.setContentsMargins(0, 0, 0, 0)
    w.export_edit = QLineEdit()
    set_text(w.export_edit, tr('导出图片完整路径'), 'setAccessibleName')
    set_text(w.export_edit, tr('结果保存位置'), 'setPlaceholderText')
    detail.addWidget(w.export_edit)
    actions.addWidget(w.output_panel)
    w.action_note = label('')
    actions.addWidget(w.action_note)
    for button in (w.process_button, w.load_button, w.export_button):
        actions.addWidget(button)
    w.workspace_splitter.addWidget(w.sidebar)
    w.workspace_splitter.setStretchFactor(0, 1)
    w.workspace_splitter.setStretchFactor(1, 0)
    w.workspace_splitter.setSizes([1100, 322])
    outer.addWidget(w.workspace_splitter, 1)
    footer_frame = QFrame(); footer_frame.setObjectName('workspaceFooter')
    footer = QVBoxLayout(footer_frame); footer.setContentsMargins(14, 0, 14, 4); footer.setSpacing(2)
    w.progress = QProgressBar(); w.progress.setTextVisible(False); w.progress.setRange(0, 1); w.progress.setValue(0); footer.addWidget(w.progress)
    status_row = QWidget()
    row = QHBoxLayout(status_row); row.setContentsMargins(0,0,0,0); row.setSpacing(10)
    w.status_label = label(tr('支持 JPEG、TIFF、PNG、WebP 和 BMP'), 'currentStatus')
    w.status_label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
    w.status_label.setFocusPolicy(Qt.ClickFocus); set_text(w.status_label, tr('当前任务状态与错误详情'), 'setAccessibleName')
    row.addWidget(w.status_label, 1); w.elapsed_label = label(''); w.elapsed_label.setWordWrap(False)
    w.elapsed_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter); row.addWidget(w.elapsed_label)
    w.cancel_button = text_widget(QPushButton, tr('取消任务')); row.addWidget(w.cancel_button)
    w.peek_hint = label(tr('按住空格查看原图'), 'muted')
    w.peek_hint.setWordWrap(False)
    w.peek_hint.hide()
    row.addWidget(w.peek_hint)
    w.device_button = QToolButton()
    w.device_button.setObjectName('disclosure')
    w.device_button.setToolButtonStyle(Qt.ToolButtonTextOnly)
    w.device_button.hide()
    row.addWidget(w.device_button)
    w.diag_toggle = QToolButton()
    w.diag_toggle.setObjectName('disclosure')
    w.diag_toggle.setCheckable(True)
    w.diag_toggle.setIcon(action_icon('diagnostics'))
    w.diag_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    set_text(w.diag_toggle, tr('诊断'))
    row.addWidget(w.diag_toggle)
    footer.addWidget(status_row)
    cancel_policy = w.cancel_button.sizePolicy()
    cancel_policy.setRetainSizeWhenHidden(False)
    w.cancel_button.setSizePolicy(cancel_policy)
    def size_status_row():
        w.elapsed_label.setMinimumWidth(w.elapsed_label.fontMetrics().horizontalAdvance(tr('已用 {0} 秒', '00000')))
    language = manager()
    language.changed.connect(size_status_row)
    status_row.destroyed.connect(lambda: language.changed.disconnect(size_status_row))
    size_status_row()
    w.diagnostics = QTextEdit(); w.diagnostics.setReadOnly(True); w.diagnostics.setMaximumHeight(120); w.diagnostics.hide()
    w.diag_toggle.toggled.connect(w.diagnostics.setVisible); footer.addWidget(w.diagnostics); outer.addWidget(footer_frame)
    w.commands = Commands(w)
    w.start_page = StartPage(w)
    w.setFocus(Qt.OtherFocusReason)
    outer.insertWidget(0, w.start_page, 1)
    for button, key in ((w.source_browse, 'source'), (w.reference_browse, 'reference'),
            (w.cancel_button, 'cancel'), (w.release_button, 'clear'), (w.export_button, 'export'),
            (w.destination_browse, 'destination'), (w.process_button, 'process'),
            (w.load_button, 'replay'), (w.refine_button, 'refine'), (w.export_browse, 'export-location')):
        w.commands.bind_button(button, key)
    set_text(w.refine_button,tr('复用快速仿色参数，继续局部校正与细节处理；另存为精细工程。'),'setToolTip')
    from PySide6.QtGui import QIcon
    for button in (w.process_button, w.load_button, w.export_button, w.export_browse):
        button.setIcon(QIcon())
    for role, text in (('source', tr('更换原图')), ('reference', tr('更换调色参考'))):
        set_text(w.materials[role].replace_button, text, 'setToolTip')
    set_text(w.export_browse, tr('更改导出设置'), 'setToolTip')
    set_text(w.export_browse, tr('更改导出设置'), 'setAccessibleName')
    w.toolbar.add_choices(w.commands.actions)
    w.layout_button = QToolButton(); set_text(w.layout_button, tr('布局')); w.layout_button.setObjectName('layoutTool')
    w.layout_button.setIcon(action_icon('layout')); w.layout_button.setIconSize(QSize(16,16))
    w.layout_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    set_text(w.layout_button, tr('双图排列'), 'setAccessibleName'); menu = QMenu(w.layout_button)
    for key in ('layout-horizontal', 'layout-vertical'): menu.addAction(w.commands.actions[key])
    w.layout_button.setMenu(menu); w.layout_button.setPopupMode(QToolButton.InstantPopup); w.toolbar.addWidget(w.layout_button)
    w.toolbar.addSeparator(); w.toolbar.addAction(w.commands.actions['fit']); w.toolbar.addAction(w.commands.actions['one-to-one'])
    spacer = QWidget(); spacer.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
    w.toolbar.addWidget(spacer); w.toolbar.addAction(w.commands.actions['sidebar'])
    w.fit_button = w.toolbar.widgetForAction(w.commands.actions['fit']); w.roi_button = w.toolbar.widgetForAction(w.commands.actions['one-to-one'])
    w.roi_button.setToolButtonStyle(Qt.ToolButtonTextOnly)
    w.toolbar.widgetForAction(w.commands.actions['sidebar']).setToolButtonStyle(Qt.ToolButtonIconOnly)
    for button in w.toolbar.findChildren(QToolButton):
        button.setFixedHeight(32)
        button.setFocusPolicy(Qt.TabFocus)
        button.setIconSize(QSize(16,16))
    w.toolbar.widgetForAction(w.commands.actions['sidebar']).setFixedWidth(34)
    for role, pane in (('source', w.source_pane), ('reference', w.reference_pane)):
        pane.imageDropped.connect(lambda path, r=role: w._accept_dropped_image(r, path)); pane.imageRequested.connect(lambda r=role: w._browse_image(r))
        card = w.materials[role]; card.imageDropped.connect(lambda path, r=role: w._accept_dropped_image(r, path))
        card.viewRequested.connect(lambda r: w.commands.actions[
            'inspect-'+r if w._command_states.get('inspect-'+r) else r].trigger())
    w.toolbar.update_choices()
    for button in w.findChildren(QPushButton):
        button.setCursor(Qt.PointingHandCursor)
    for button in w.findChildren(QToolButton):
        button.setCursor(Qt.PointingHandCursor)
    w.chrome = TitleBar(w, w.commands); w.project_title = w.chrome.document; w.chrome.install_native()
