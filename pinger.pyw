import subprocess
import sys
from PyQt6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRectF,
    Qt,
    QThread,
    pyqtProperty,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


def render_pinger_logo(size: int) -> QPixmap:
    """Генерирует иконку Pinger в стиле тёмного жидкого стекла с радаром."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    s = float(size)
    margin = s * 0.04
    rect = QRectF(margin, margin, s - 2 * margin, s - 2 * margin)
    radius = s * 0.28

    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)

    # 1. Основной тёмный градиент стекла
    bg_grad = QLinearGradient(0, 0, 0, s)
    bg_grad.setColorAt(0.0, QColor(32, 32, 36, 255))
    bg_grad.setColorAt(0.5, QColor(14, 14, 16, 255))
    bg_grad.setColorAt(1.0, QColor(8, 8, 9, 255))
    painter.fillPath(path, QBrush(bg_grad))

    # 2. Верхний световой блик стекла
    sheen_grad = QLinearGradient(0, 0, s, s * 0.55)
    sheen_grad.setColorAt(0.0, QColor(255, 255, 255, 45))
    sheen_grad.setColorAt(0.6, QColor(255, 255, 255, 10))
    sheen_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.fillPath(path, QBrush(sheen_grad))

    # 3. Внешняя стеклянная обводка
    border_grad = QLinearGradient(0, 0, 0, s)
    border_grad.setColorAt(0.0, QColor(255, 255, 255, 110))
    border_grad.setColorAt(0.5, QColor(255, 255, 255, 35))
    border_grad.setColorAt(1.0, QColor(255, 255, 255, 20))
    painter.setPen(QPen(QBrush(border_grad), max(1.0, s * 0.02)))
    painter.drawPath(path)

    center = QPoint(int(s / 2), int(s / 2))

    # 4. Волны сетевого радара
    wave_configs = [
        (0.35, 35),
        (0.24, 70),
        (0.14, 120),
    ]
    for r_factor, alpha in wave_configs:
        pen = QPen(QColor(255, 255, 255, alpha), max(1.0, s * 0.025))
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        r = s * r_factor
        painter.drawEllipse(QRectF(s / 2 - r, s / 2 - r, r * 2, r * 2))

    # 5. Мягкое свечение центрального импульса
    glow_r = s * 0.16
    glow = QRadialGradient(s / 2, s / 2, glow_r)
    glow.setColorAt(0.0, QColor(255, 255, 255, 150))
    glow.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(glow))
    painter.drawEllipse(QRectF(s / 2 - glow_r, s / 2 - glow_r, glow_r * 2, glow_r * 2))

    # 6. Центральная яркая точка
    dot_r = s * 0.065
    painter.setBrush(QBrush(QColor(255, 255, 255, 255)))
    painter.drawEllipse(QRectF(s / 2 - dot_r, s / 2 - dot_r, dot_r * 2, dot_r * 2))

    painter.end()
    return pixmap


def create_app_icon() -> QIcon:
    """Создаёт многоразмерную иконку приложения для панели задач Windows."""
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(render_pinger_logo(sz))
    return icon


class PingWorker(QThread):
    """Отдельный поток для выполнения ping без зависания интерфейса."""

    line_ready = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, url, num, size):
        super().__init__()
        self.url = url
        self.num = num
        self.size = size

    def run(self):
        try:
            command = ["ping", "-n", self.num, "-l", self.size, self.url]
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="cp866",
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            for line in process.stdout:
                self.line_ready.emit(line.rstrip())
            process.wait()
        except Exception as e:
            self.line_ready.emit(f"Ошибка выполнения: {e}")
        finally:
            self.finished_signal.emit()


class SmoothButton(QPushButton):
    """Кнопка с плавной 60 FPS анимацией цвета и свечения."""

    def __init__(self, text):
        super().__init__(text)
        self._bg_val = 255
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(46)
        self.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        self.anim = QPropertyAnimation(self, b"bg_val")
        self.anim.setDuration(200)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(22)
        self.shadow.setColor(QColor(255, 255, 255, 45))
        self.shadow.setOffset(0, 0)
        self.setGraphicsEffect(self.shadow)

        self.update_style()

    @pyqtProperty(int)
    def bg_val(self):
        return self._bg_val

    @bg_val.setter
    def bg_val(self, val):
        self._bg_val = val
        self.update_style()

    def update_style(self):
        c = self._bg_val
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: rgb({c}, {c}, {c});
                color: #080808;
                border-radius: 16px;
                border: none;
                letter-spacing: 1px;
            }}
            QPushButton:disabled {{
                background-color: rgba(255, 255, 255, 0.12);
                color: rgba(255, 255, 255, 0.35);
            }}
        """)

    def enterEvent(self, event):
        if self.isEnabled():
            self.anim.stop()
            self.anim.setEndValue(205)
            self.anim.start()
            self.shadow.setColor(QColor(255, 255, 255, 110))
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled():
            self.anim.stop()
            self.anim.setEndValue(255)
            self.anim.start()
            self.shadow.setColor(QColor(255, 255, 255, 45))
        super().leaveEvent(event)


class GlassCanvas(QWidget):
    """Кастомный стеклянный корпус с идеальным сглаживанием краёв."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.radius = 28.0

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)

        bg_grad = QLinearGradient(0, 0, 0, self.height())
        bg_grad.setColorAt(0.0, QColor(24, 24, 26, 238))
        bg_grad.setColorAt(0.4, QColor(14, 14, 15, 244))
        bg_grad.setColorAt(1.0, QColor(9, 9, 10, 250))
        painter.fillPath(path, QBrush(bg_grad))

        sheen_grad = QLinearGradient(0, 0, self.width(), self.height() * 0.45)
        sheen_grad.setColorAt(0.0, QColor(255, 255, 255, 22))
        sheen_grad.setColorAt(0.5, QColor(255, 255, 255, 5))
        sheen_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillPath(path, QBrush(sheen_grad))

        border_grad = QLinearGradient(0, 0, 0, self.height())
        border_grad.setColorAt(0.0, QColor(255, 255, 255, 65))
        border_grad.setColorAt(0.5, QColor(255, 255, 255, 22))
        border_grad.setColorAt(1.0, QColor(255, 255, 255, 12))

        pen = QPen(QBrush(border_grad), 1.2)
        painter.setPen(pen)
        painter.drawPath(path)


class GlassPingApp(QWidget):

    def __init__(self):
        super().__init__()
        self.old_pos = None
        self.init_ui()
        self.animate_open()

    def init_ui(self):
        self.setWindowTitle("Pinger")
        self.setWindowIcon(create_app_icon())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.resize(470, 590)
        self.setWindowOpacity(0.0)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        self.glass_body = GlassCanvas(self)
        outer_layout.addWidget(self.glass_body)

        window_shadow = QGraphicsDropShadowEffect(self)
        window_shadow.setBlurRadius(28)
        window_shadow.setColor(QColor(0, 0, 0, 180))
        window_shadow.setOffset(0, 6)
        self.glass_body.setGraphicsEffect(window_shadow)

        layout = QVBoxLayout(self.glass_body)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(14)

        # --- Верхняя панель с логотипом и названием ---
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)

        logo_label = QLabel()
        logo_label.setFixedSize(28, 28)
        logo_label.setPixmap(render_pinger_logo(28))
        logo_label.setStyleSheet("background: transparent;")

        title = QLabel("Pinger")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet(
            "color: rgba(255, 255, 255, 0.94); letter-spacing: 1px; background:"
            " transparent;"
        )

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(30, 30)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.animate_close)
        btn_close.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 0.07);
                color: rgba(255, 255, 255, 0.7);
                border-radius: 15px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.22);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.3);
            }
        """)

        top_bar.addWidget(logo_label)
        top_bar.addWidget(title)
        top_bar.addStretch()
        top_bar.addWidget(btn_close)
        layout.addLayout(top_bar)
        layout.addSpacing(4)

        # --- Поля ввода ---
        self.input_url = self.create_glass_input(
            layout, "ЦЕЛЬ (URL ИЛИ IP)", "google.com"
        )
        self.input_num = self.create_glass_input(layout, "КОЛИЧЕСТВО ПАКЕТОВ", "4")
        self.input_size = self.create_glass_input(
            layout, "РАЗМЕР ПАКЕТА (БАЙТ)", "32"
        )

        layout.addSpacing(4)

        # --- Кнопка запуска ---
        self.btn_start = SmoothButton("ЗАПУСТИТЬ PING")
        self.btn_start.clicked.connect(self.start_ping)
        layout.addWidget(self.btn_start)

        layout.addSpacing(4)

        # --- Терминал вывода ---
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont("Consolas", 9))
        self.console.setPlaceholderText("Ожидание запуска...")
        self.console.setStyleSheet("""
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.48);
                color: rgba(255, 255, 255, 0.88);
                border: 1px solid rgba(255, 255, 255, 0.09);
                border-radius: 18px;
                padding: 14px;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 8px 4px 8px 0px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.22);
                border-radius: 3px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(255, 255, 255, 0.4);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        layout.addWidget(self.console)

    def create_glass_input(self, parent_layout, label_text, default_val):
        lbl = QLabel(label_text)
        lbl.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl.setStyleSheet(
            "color: rgba(255, 255, 255, 0.48); letter-spacing: 1px; background:"
            " transparent;"
        )
        parent_layout.addWidget(lbl)

        field = QLineEdit()
        field.setText(default_val)
        field.setFixedHeight(42)
        field.setFont(QFont("Consolas", 10))
        field.setStyleSheet("""
            QLineEdit {
                background-color: rgba(255, 255, 255, 0.05);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.10);
                border-radius: 14px;
                padding-left: 14px;
                padding-right: 14px;
            }
            QLineEdit:hover {
                background-color: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.22);
            }
            QLineEdit:focus {
                background-color: rgba(255, 255, 255, 0.11);
                border: 1px solid rgba(255, 255, 255, 0.80);
            }
        """)
        parent_layout.addWidget(field)
        return field

    def start_ping(self):
        url = self.input_url.text().strip()
        num = self.input_num.text().strip()
        size = self.input_size.text().strip()

        if not url or not num.isdigit() or not size.isdigit():
            self.console.setText(
                "Ошибка: проверьте правильность ввода URL и числовых полей."
            )
            return

        self.btn_start.setEnabled(False)
        self.btn_start.setText("ВЫПОЛНЯЕТСЯ...")
        self.console.clear()

        self.worker = PingWorker(url, num, size)
        self.worker.line_ready.connect(self.append_console)
        self.worker.finished_signal.connect(self.on_ping_finished)
        self.worker.start()

    def append_console(self, text):
        self.console.append(text)
        scrollbar = self.console.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def on_ping_finished(self):
        self.btn_start.setEnabled(True)
        self.btn_start.setText("ЗАПУСТИТЬ PING")

    def animate_open(self):
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(260)
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade_anim.start()

    def animate_close(self):
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(180)
        self.fade_anim.setStartValue(1.0)
        self.fade_anim.setEndValue(0.0)
        self.fade_anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self.fade_anim.finished.connect(self.close)
        self.fade_anim.start()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.old_pos is not None:
            delta = QPoint(event.globalPosition().toPoint() - self.old_pos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.old_pos = None


if __name__ == "__main__":
    # Отделяем иконку в панели задач Windows от стандартной иконки Python
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("pinger.glass.app.1")
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setWindowIcon(create_app_icon())
    window = GlassPingApp()
    window.show()
    sys.exit(app.exec())
