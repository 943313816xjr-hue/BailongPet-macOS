import sys
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget,QApplication

class GlassPanel(QWidget):
    scale_percent=100
    def __init__(self,parent,flags):
        super().__init__(parent,flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        if sys.platform=='darwin' and self.windowType()==Qt.WindowType.Tool:
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow,True)
    def showEvent(self,event):
        super().showEvent(event)
        if sys.platform!='darwin' or QApplication.platformName()!='cocoa':return
        try:
            import AppKit as A,objc
            view=objc.objc_object(c_void_p=int(self.winId()))
            if self.windowType()==Qt.WindowType.Tool:
                view.window().setHidesOnDeactivate_(False)
            host=view.superview()
            if host is None:return
            if getattr(self,'glass',None) is None:
                self.glass=A.NSGlassEffectView.alloc().initWithFrame_(view.frame())
                self.glass.setAppearance_(A.NSAppearance.appearanceNamed_(A.NSAppearanceNameAqua))
                self.glass.setTintColor_(A.NSColor.colorWithSRGBRed_green_blue_alpha_(.82,.76,1,.14))
                self.glass.setAutoresizingMask_(A.NSViewWidthSizable|A.NSViewHeightSizable)
            if self.glass.superview()!=host:
                host.addSubview_positioned_relativeTo_(self.glass,A.NSWindowBelow,view)
            self.glass.setFrame_(view.frame())
            self.glass.setCornerRadius_(min(19*self.scale_percent/100,self.height()/2))
            view.window().setHasShadow_(True)
        except Exception as error:
            self.glass=None
            print('Glass fallback:',error)
    def paintEvent(self,event):
        from PySide6.QtGui import QColor,QLinearGradient,QPen
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        frame=QRectF(self.rect()).adjusted(.65,.65,-.65,-.65)
        radius=min(19*self.scale_percent/100,frame.height()/2)
        g=QLinearGradient(frame.topLeft(),frame.bottomRight())
        alpha=95 if getattr(self,'glass',None) is not None else 220
        g.setColorAt(0,QColor(255,255,255,alpha+30))
        g.setColorAt(.52,QColor(244,241,255,alpha))
        g.setColorAt(1,QColor(225,235,255,alpha+12))
        edge=QLinearGradient(frame.topLeft(),frame.bottomLeft())
        edge.setColorAt(0,QColor(255,255,255,240))
        edge.setColorAt(.58,QColor(255,255,255,70))
        edge.setColorAt(1,QColor(255,255,255,170))
        painter.setBrush(g);painter.setPen(QPen(edge,1.2))
        painter.drawRoundedRect(frame,radius,radius)

class HistoryGlass(GlassPanel):
    """Titled window. Keep system window controls and Qt input above AppKit glass."""
    def __init__(self,parent,flags):
        super().__init__(parent,flags)
        self._panes=[]
        self._surfaces=[]
        self._ready=False

    def track_history_panes(self,*widgets):
        self._panes=widgets
        for pane in widgets:pane.installEventFilter(self)

    def eventFilter(self,obj,event):
        from PySide6.QtCore import QEvent
        if self._ready and event.type() in (QEvent.Resize,QEvent.Move,QEvent.Show,QEvent.Hide):
            self._sync_glass()
        return super().eventFilter(obj,event)

    def _sync_glass(self):
        from PySide6.QtCore import QPoint
        import Quartz
        v=self._native
        host=v.superview()
        if host is None:return
        Quartz.CATransaction.begin()
        try:
            Quartz.CATransaction.setDisableActions_(True)
            self.glass.setFrame_(host.bounds())
            # Qt uses a top-left origin. AppKit may have an unflipped parent.
            for widget,surface in zip(self._panes,self._surfaces):
                pt=widget.mapTo(self,QPoint(0,0))
                y=pt.y() if v.isFlipped() else self.height()-pt.y()-widget.height()
                frame=v.convertRect_toView_(((pt.x(),y),(widget.width(),widget.height())),host)
                surface.setHidden_(widget.isHidden() or widget.width()<2)
                surface.setFrame_(frame)
        finally:
            Quartz.CATransaction.commit()

    def showEvent(self,event):
        super().showEvent(event)
        if getattr(self,'glass',None) is None:return
        try:
            import AppKit as A,objc
            self._native=view=objc.objc_object(c_void_p=int(self.winId()))
            win=view.window()
            win.setOpaque_(False)
            win.setBackgroundColor_(A.NSColor.clearColor())
            win.setTitlebarAppearsTransparent_(True)
            win.setAppearance_(A.NSAppearance.appearanceNamed_(A.NSAppearanceNameAqua))
            host=view.superview()
            self.glass.setStyle_(A.NSGlassEffectViewStyleRegular)
            self.glass.setCornerRadius_(18)
            self.glass.setTintColor_(None)
            for i,pane in enumerate(self._panes):
                if i>=len(self._surfaces):
                    surface=A.NSGlassEffectView.alloc().initWithFrame_(((0,0),(1,1)))
                    surface.setStyle_(A.NSGlassEffectViewStyleClear)
                    surface.setCornerRadius_(16)
                    surface.setTintColor_(None)
                    self._surfaces.append(surface)
                surface=self._surfaces[i]
                if surface.superview()!=host:
                    host.addSubview_positioned_relativeTo_(surface,A.NSWindowBelow,view)
            self._sync_glass()
            self._ready=True
            self.update()
        except Exception as error:
            self._ready=False
            print('History glass fallback:',error)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self._ready:self._sync_glass()

    def paintEvent(self,event):
        if not self._ready:
            return super().paintEvent(event)
        from PySide6.QtGui import QColor
        # Let the native glass draw the background. No opaque Qt window fill.
        p=QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(),QColor(0,0,0,0))
        p.end()
