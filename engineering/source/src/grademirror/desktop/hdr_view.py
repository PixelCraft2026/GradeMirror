"""Present verified HDR originals and exact graded results on the workbench."""
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import uuid

from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtWidgets import QWidget, QToolButton
from .i18n import tr
from .language import set_text
from ..hdr_frame import MAX_SIDE, read_frame


class ImageSurface(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        # A native ancestor for the photo would also redirect title-bar hit tests.
        for attr in (Qt.WA_DontCreateNativeAncestors, Qt.WA_NativeWindow, Qt.WA_PaintOnScreen, Qt.WA_NoSystemBackground,
                     Qt.WA_TransparentForMouseEvents):
            self.setAttribute(attr)
        self.chain = None
        self.presented = None
        self.hide()

    def paintEngine(self):
        return None

    def paintEvent(self, event):
        if self.chain and self.presented is not None:
            try:
                self.chain.repaint()
            except OSError:
                self.reset()  # Recreate from the retained frame on the next refresh.

    def nativeEvent(self, kind, message):
        from ctypes import wintypes, cast, POINTER
        if cast(int(message), POINTER(wintypes.MSG)).contents.message == 0x84:  # WM_NCHITTEST
            return True, -1  # HTTRANSPARENT: the normal canvas handles pan and zoom
        return super().nativeEvent(kind,message)

    def draw(self, key, frame, rect):
        from .hdr_dxgi import Surface
        if self.geometry().getRect() != rect:
            self.setGeometry(*rect)
        if self.presented != key:
            w,h,pixels = frame
            if not self.chain:
                self.chain = Surface(int(self.winId()),w,h)
            self.chain.present(pixels,w,h)
            self.presented = key
        if not self.isVisible():
            self.show()
            self.raise_()

    def reset(self):
        self.hide()
        if self.chain:
            self.chain.close()
        self.chain = self.presented = None


@dataclass
class RenderedResult:
    directory: TemporaryDirectory
    path: Path
    digest: str


class ProofProgress:
    """Read advisory progress for just this proof, without querying the busy host."""
    def __init__(self):
        self.started = time.monotonic()
        self.file = None
        self.decoding = False
        self.last = {}

    def read(self):
        from ..live_json import read_live_json
        from ..common import GMError
        if self.decoding:
            return {"stage": "display"}
        if self.file:
            try:
                row = read_live_json(self.file, timeout=0)
                if isinstance(row.get("stage"), str):
                    self.last = row
            except (OSError, ValueError, GMError):
                pass
        return self.last

    def label(self, row, now):
        elapsed = int(now - self.started)
        stage = row.get("stage")
        done, total = row.get("done"), row.get("total")
        if stage == "gain" and type(done) is int and type(total) is int and 0 <= done <= total and total:
            return (tr("HDR · 增益 {0}/{1}", done, total),
                    tr("正在生成增益图，已完成 {0}/{1} 块，用时 {2} 秒。", done, total, elapsed))
        name = {
            "source": tr("校验原图"), "luminance": tr("读取亮度"),
            "model": tr("加载模型"), "detail": tr("还原细节"),
            "verify": tr("校验结果"), "encode": tr("生成预览"),
            "display": tr("显示预览"), "reuse": tr("复用增益图")
        }.get(stage, tr("准备底图"))
        return (tr("HDR · {0} {1}s", name, elapsed),
                tr("{0}，已用时 {1} 秒。完成前显示 SDR 底图。", name, elapsed))


def exact_result(backend, address, alpha, quality, *, progress=None):
    from ..light import runtime as rt
    root = None
    if progress and rt.application():
        root = rt.data_root()/"hdr-jobs"
        root.mkdir(parents=True, exist_ok=True)
    directory = TemporaryDirectory(prefix="gmh-", dir=root)
    path = Path(directory.name)/"proof.jpg"
    if progress:
        progress.file = path.parent/"progress.json"
    try:
        reply = backend.export(*address,path,alpha,str(uuid.uuid4()),
                               dict(range="hdr",format="jpeg",quality=quality))
        if reply.get("status") != "SUCCEEDED" or not path.is_file():
            raise ValueError("HDR_PROOF_EXPORT_INCOMPLETE")
        if progress:
            progress.decoding = True
        return RenderedResult(directory,path,reply["output_sha256"])
    except BaseException:
        directory.cleanup()
        raise


class HdrView:
    def __init__(self, window):
        self.w = window
        self.button = QToolButton()
        self.button.setObjectName("hdrTool")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setFixedHeight(32)
        self.button.setCheckable(True)
        self.button.setChecked(True)
        self.button.setText("HDR")
        sidebar = window.commands.actions['sidebar']
        self.action = window.toolbar.insertWidget(sidebar, self.button)
        self.action.setVisible(False)
        self.surfaces = {}
        self.frames = {}
        self.failed = {}
        self.first_seen = {}
        self.displays = {}
        self.next_display = 0.
        self.result = self.result_key = self.future = self.running = None
        self.export_waiting = False
        self.progress = self.progress_stage = None
        self.window_presenting = False
        self._rendering = False
        self._refresh_queued = False
        self.timer = QTimer(window)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.refresh)
        self.button.toggled.connect(self.toggle)
        window.slider.valueChanged.connect(lambda value:self.reset_surface("result"))
        for role in ("source","reference","result"):
            window._pane(role).panMoved.connect(lambda x,y,r=role:self.reset_surface(r))
            window._pane(role).viewportResized.connect(lambda r=role:self.relayout(r))
        self.timer.start()

    def relayout(self,role):
        surface = self.surfaces.get(role)
        pane = self.w._pane(role)
        if surface and surface.presented and not pane._native and not self.w.isMinimized():
            geom = self.layout(pane)
            if geom and geom[1] is None and surface.presented[4] is None:
                if surface.geometry().getRect() != geom[2]:
                    surface.setGeometry(*geom[2])
                    surface.repaint()

    def covers_fit(self, role):
        if not self.button.isChecked() or self.w._pane(role)._native:
            return False
        surface = self.surfaces.get(role)
        key = self.running[1] if self.running and self.running[0] == role else getattr(surface,"presented",None)
        return bool(key and key[4] is None and key[0] == self.w._epoch and key[1] == self.source(role)
                    and key[-1] == self.button.isChecked())

    def toggle(self):
        self.failed.clear()
        if not self.button.isChecked():
            # The ordinary PhotoPane already owns the SDR image or native
            # tiles. Reveal it immediately, including panes hidden by a peek.
            for role in self.surfaces:
                self.reset_surface(role)
            self.update_window_transitions()
            # A resize covered by HDR may have skipped a larger SDR proxy.
            # Let the usual viewport logic request it, without resetting ROI.
            w = self.w
            if w.roi is None and not (w._closing or w._closed or w.isMinimized()):
                w._resize_detail_view()
        else:
            self.next_display = 0.
        self.refresh()

    def rendering_result(self):
        # The result host serves one IPC request at a time. An ordinary preview
        # submitted behind a full HDR export would spend its deadline in line,
        # and its timeout would abort both the export and the resident session.
        return self._rendering and self.future is not None and not self.future.done()

    def defer_refresh(self):
        if not self.rendering_result():
            return False
        # Re-evaluate current roles, ROI and strength on the GUI thread once
        # the proof is ready. Never save a queue of obsolete view requests.
        self.w._display_refresh_pending = True
        if not self._refresh_queued:
            self._refresh_queued = True
            self.w._log("hdr_session_refresh_queued", native=self.w.roi is not None)
        return True

    def defer_export(self):
        if self.running and self.running[0] == "result":
            self.export_waiting = True
            return True
        return False

    def close(self):
        self.timer.stop()
        for surface in self.surfaces.values():
            surface.reset()
        self.frames.clear()
        self.result = self.future = self.running = self.progress = None
        self.update_window_transitions()

    def update_window_transitions(self):
        presenting = any(s.presented is not None for s in self.surfaces.values())
        if presenting != self.window_presenting:
            from .hdr_dxgi import set_hdr_window_transitions
            try:
                set_hdr_window_transitions(int(self.w.winId()),presenting)
            except OSError as error:
                self.w._log("hdr_window_transitions_unavailable",message=str(error))
            self.window_presenting = presenting

    def reset_surface(self, role):
        surface = self.surfaces.get(role)
        if surface and (surface.isVisible() or surface.chain):
            surface.reset()

    def source(self, role):
        w = self.w
        original = "source" if role == "result" else role
        imported = w._import_geometry.get(original,{})
        record = (w.project or {}).get(original,{})
        meta = w._source_image_metadata if original == "source" and w.binding else {}
        path = record.get("canonical_path" if original == "source" else "local_path") or imported.get("path")
        if imported.get("path") != path:
            imported = {}
        key = meta.get("hdr_gain_map") if meta else imported.get("hdr")
        digest = meta.get("sha256") or record.get("byte_sha256") or imported.get("sha256")
        return (str(path),digest) if key and path and digest else None

    def layout(self, pane):
        grid = pane.image_grid
        if not grid:
            return None
        sw,sh = grid["width"],grid["height"]
        pw,ph = pane.photo.width(),pane.photo.height()
        dpr = pane.photo.devicePixelRatioF()
        if pane._native and pane.native_view and pane.image_roi:
            cx,cy,_,_ = pane.native_view
            x0,y0,x1,y1 = pane.image_roi
            # Only the visible rectangle is needed, including while panning.
            import math
            x0 = max(x0,math.floor(cx-pw*dpr/2)); x1 = min(x1,math.ceil(cx+pw*dpr/2))
            y0 = max(y0,math.floor(cy-ph*dpr/2)); y1 = min(y1,math.ceil(cy+ph*dpr/2))
            if x1<=x0 or y1<=y0:
                return None
            rect = (round(pw/2+(x0-cx)/dpr), round(ph/2+(y0-cy)/dpr),
                    max(1,round((x1-x0)/dpr)),max(1,round((y1-y0)/dpr)))
            return min(MAX_SIDE,max(x1-x0,y1-y0)), (x0,y0,x1,y1),rect
        if pane._native:
            return None
        scale = min(pw/sw,ph/sh)
        width,height = max(1,round(sw*scale)),max(1,round(sh*scale))
        return (min(MAX_SIDE,max(1,round(max(width,height)*dpr))),None,
                ((pw-width)//2,(ph-height)//2,width,height))

    def display(self, role, pane, refresh):
        if refresh or role not in self.displays:
            from .hdr_dxgi import display_for
            try:
                pos = pane.photo.mapTo(self.w,QPoint(0,0))
                dpr = self.w.devicePixelRatioF()
                rect = tuple(round(v*dpr) for v in (pos.x(),pos.y(),pane.photo.width(),pane.photo.height()))
                state = display_for(int(self.w.winId()),rect)
            except (OSError,ValueError) as error:
                state = None
                if self.displays.get(role,False) is not None:
                    self.w._log("hdr_display_unavailable",role=role,message=str(error))
            self.displays[role] = state
        return self.displays[role]

    def refresh(self):
        w = self.w
        if w.isMinimized():
            return
        if w._closing or w._closed:
            for role in self.surfaces:
                self.reset_surface(role)
            return
        if self.future and self.future.done():
            role,key,result_key = self.running
            try:
                frame, rendition = self.future.result()
                self.frames[role,key[-1]] = key,frame
                w._log("hdr_preview_ready", role=role, hdr=key[-1], native=key[4] is not None,
                       width=frame[0], height=frame[1])
                if rendition is not None:
                    self.result_key,self.result = result_key,rendition
            except Exception as error:
                self.failed[role] = key
                w._log("hdr_preview_failed",role=role,message=str(error),
                       code=getattr(error, "code", type(error).__name__))
            self.future = self.running = self.progress = None
            self._rendering = self._refresh_queued = False
        if self.export_waiting and not self.running:
            self.export_waiting = False
            if w.binding and not w.busy and not w._release_pending:
                w._export_clicked()
            return
        now = time.monotonic()
        probe = now >= self.next_display
        if probe:
            self.next_display = now+2.
        visible = w._visible_roles()
        statuses = []
        requests = []
        active_result = None
        show_hdr = self.button.isChecked()
        for role in ("source","reference","result"):
            pane = w._pane(role)
            source = self.source(role)
            if not source or (role=="result" and not w.binding):
                self.reset_surface(role)
                self.frames.pop((role,False),None)
                self.frames.pop((role,True),None)
                continue
            if role not in visible or not pane.isVisible():
                # A momentary comparison hides the parent. Keep the existing result
                # surface available on release without creating a new swap chain.
                if role == "result" and w._peeking and pane.isHidden() and show_hdr:
                    continue
                self.reset_surface(role)
                continue
            if not show_hdr:
                # A completed HDR job may populate the cache above, but must
                # never cover the SDR canvas or schedule a second rendition.
                self.reset_surface(role)
                statuses.append("sdr")
                continue
            screen = self.display(role,pane,probe)
            if not screen or not screen.hdr:
                self.reset_surface(role)
                statuses.append("screen")
                continue
            geom = self.layout(pane)
            if not geom or pane._image is None:
                self.reset_surface(role)
                statuses.append("wait")
                continue
            side,roi,rect = geom
            if roi is None and screen.width and screen.height:
                # One fit texture covers every window size on this monitor.
                sw,sh = pane.image_grid["width"],pane.image_grid["height"]
                scale = min(1.,screen.width/sw,screen.height/sh)
                side = min(MAX_SIDE,max(1,round(max(sw,sh)*scale)))
            result_key = None
            if role=="result":
                alpha = w.slider.value()/100
                if alpha != w.last_result_alpha or w.pending_alpha is not None or w.slider.isSliderDown():
                    self.reset_surface(role)
                    statuses.append("wait")
                    continue
                quality = getattr(w,"_export_options",{}).get("quality",100)
                result_key = (w.job_id,w.attempt_id,alpha,quality)
                active_result = result_key
            key = (w._epoch,source,result_key,side,roi,screen,show_hdr)
            if self.failed.get(role) == key:
                self.reset_surface(role)
                statuses.append("failed")
                continue
            cached = self.frames.get((role,show_hdr))
            if cached and cached[0] == key:
                try:
                    if role not in self.surfaces:
                        self.surfaces[role] = ImageSurface(pane.photo)
                        pane.hdr_surface = self.surfaces[role]
                    self.surfaces[role].draw(key,cached[1],rect)
                    statuses.append("hdr")
                except (ValueError,OSError) as error:
                    self.reset_surface(role)
                    self.failed[role] = key
                    w._log("hdr_present_failed",role=role,message=str(error))
                    statuses.append("failed")
                continue
            self.reset_surface(role)
            statuses.append("wait")
            if result_key or roi is not None:
                previous = self.first_seen.get(role)
                if not previous or previous[0] != key:
                    self.first_seen[role] = key,now
                    continue
                if now-previous[1] < .45:
                    continue
            requests.append((role,key,source,result_key,side,roi,screen))
        if self.result_key != active_result and not w.binding:
            self.result_key = self.result = None
        self.action.setVisible(bool(statuses))
        self.update_window_transitions()
        if statuses:
            state = next((s for s in ("failed","wait","screen","sdr") if s in statuses),"hdr")
            title, tip = {
                "hdr":("HDR",tr("切换到 SDR 预览。导出设置保持不变。")),
                "wait":(tr("HDR 准备中"),tr("正在准备当前视图。就绪前显示 SDR 底图。")),
                "screen":(tr("SDR · 显示器"),tr("此视图所在屏幕未提供可用的 Windows HDR 输出。")),
                "failed":(tr("SDR · HDR 未就绪"),tr("HDR 预览失败，当前显示 SDR。切换此按钮可重试。")),
                "sdr":("SDR",tr("切换到 HDR 预览。导出设置保持不变。")),
            }[state]
            if state == "wait" and self.progress:
                row = self.progress.read()
                title, tip = self.progress.label(row, now)
                stage = row.get("stage", "start")
                if self.progress_stage != stage:
                    self.progress_stage = stage
                    w._log("hdr_proof_progress",stage=stage,done=row.get("done"),total=row.get("total"))
            if self.button.property("display") != state:
                self.button.setProperty("display", state)
                self.button.style().unpolish(self.button)
                self.button.style().polish(self.button)
            set_text(self.button,title)
            set_text(self.button,tip,"setToolTip")
        if (requests and not self.future and not w.busy and not w.preview_inflight
                and not w._release_pending and not w._keepalive_inflight
                and not w._display_refresh_pending):
            role,key,source,result_key,side,roi,screen = requests[0]
            address = (w.store_root,w.job_id,w.attempt_id,dict(w.binding)) if result_key else None
            prior = self.result if self.result_key == result_key else None
            backend = w.backend
            self._rendering = result_key is not None and prior is None
            self.progress_stage = None
            self.progress = progress = ProofProgress() if self._rendering else None
            def work():
                rendition = prior
                if result_key and rendition is None:
                    rendition = exact_result(backend,address,*result_key[2:],progress=progress)
                path,digest = (rendition.path,rendition.digest) if rendition else source
                return read_frame(path,side,screen.headroom,screen.white,roi,digest),rendition
            self._refresh_queued = False
            self.running = role,key,result_key
            self.future = w._run("hdr_preview",work,lambda value,error:None)

