"""Manual macOS smoke test with sample data, no network or real conversations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()/'app'))
import AppKit,objc
from PySide6.QtWidgets import QApplication,QSplitter
from PySide6.QtTest import QTest
from PySide6.QtCore import QPoint
from chat_ui import ChatWindow

app=QApplication([])
w=ChatWindow()
w.list.addItems(['今天的计划','整理文件'])
w.view.setPlainText('这是测试消息。')
w.show()
def verify():
    QTest.qWait(300)
    native=objc.objc_object(c_void_p=int(w.winId()))
    assert w._ready and native.window().backgroundColor().alphaComponent()==0
    assert len(w._surfaces)==3
    for pane,surface in zip(w._panes,w._surfaces):
        f=surface.frame()
        p=pane.mapTo(w,QPoint(0,0))
        assert abs(f.origin.x-p.x())<1
        assert abs(w.height()-f.origin.y-f.size.height-p.y())<1
        assert f.size.width==pane.width() and f.size.height==pane.height()
verify()
w.editor.setPlainText('未发送草稿')
w.resize(740,510)
w.findChild(QSplitter).setSizes([150,540])
verify()
w.close()
w.show()
verify()
assert w.editor.toPlainText()=='未发送草稿'
w.hide()
print('OK · history glass, split view, resize and draft')
