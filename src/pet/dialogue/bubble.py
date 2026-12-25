"""
bubble.py - 对话气泡卡片组件
暖白半透明毛玻璃质感、精致细红边框与柔和阴影，支持屏幕边界自动钳制与定时隐去。
彻底修复开机无文字红色空框残留问题。
"""

from typing import Optional
from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QColor, QFont, QGuiApplication
from PySide6.QtWidgets import QWidget, QLabel, QGraphicsDropShadowEffect


class SpeechBubble(QWidget):
    """Semi-transparent warm-white frosted speech bubble above pet's head."""

    SCREEN_MARGIN: int = 8

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent, Qt.SubWindow | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        self.label = QLabel(self)
        self.label.setFont(QFont("Microsoft YaHei UI", 9, QFont.DemiBold))
        self.label.setStyleSheet(
            """
            QLabel {
                background-color: rgba(252, 249, 245, 242);
                color: #262322;
                border: 1.5px solid rgba(188, 52, 58, 0.78);
                border-radius: 12px;
                padding: 7px 14px;
            }
            """
        )
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(14)
        shadow.setColor(QColor(28, 18, 18, 68))
        shadow.setOffset(0, 4)
        self.label.setGraphicsEffect(shadow)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

        # 核心修复：构造初始阶段强行彻底隐藏，杜绝开机空矩形红框残留
        self.hide()

    def show_text(self, text: str, global_pos: QPoint, duration_ms: int = 3500):
        if not text or not str(text).strip():
            self.hide()
            return
        self.label.setText(str(text).strip())
        self.label.adjustSize()
        self.resize(self.label.sizeHint())

        # 居中对齐在头顶，并按所在屏幕可用区域自动钳制，防止气泡被左右/顶部边缘裁切
        x = global_pos.x() - self.width() // 2
        y = global_pos.y() - self.height() - 10

        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        if screen is not None:
            geom = screen.availableGeometry()
            margin = self.SCREEN_MARGIN
            min_x = geom.left() + margin
            max_x = max(min_x, geom.right() - self.width() - margin)
            min_y = geom.top() + margin
            max_y = max(min_y, geom.bottom() - self.height() - margin)
            x = max(min_x, min(x, max_x))
            y = max(min_y, min(y, max_y))

        self.move(x, y)
        self.show()
        self.hide_timer.start(duration_ms)
