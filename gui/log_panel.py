"""
Panel de Consola de Logs y Diagnóstico en Tiempo Real (Clean Light Theme).
"""

from datetime import datetime
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QColor, QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QApplication,
)
from core.serial_manager import TransactionRecord, SerialStatus


class LogPanel(QWidget):
    """
    Consola visual para registrar eventos de comunicación COM,
    pasos de simulación y mensajes del sistema con formato coloreado.
    """

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Barra superior de la consola
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("📟 Registro de Eventos y Comunicaciones")
        title.setStyleSheet("font-weight: 700; color: #1E293B; font-size: 13px;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        self.chk_autoscroll = QCheckBox("Auto-scroll")
        self.chk_autoscroll.setChecked(True)
        self.chk_autoscroll.setStyleSheet("color: #64748B; font-size: 11px;")
        header_layout.addWidget(self.chk_autoscroll)

        btn_copy = QPushButton("Copiar")
        btn_copy.setToolTip("Copiar todo el registro al portapapeles")
        btn_copy.setStyleSheet("font-size: 11px; padding: 3px 10px;")
        btn_copy.clicked.connect(self._copy_to_clipboard)
        header_layout.addWidget(btn_copy)

        btn_clear = QPushButton("Limpiar")
        btn_clear.setToolTip("Limpiar la consola")
        btn_clear.setStyleSheet("font-size: 11px; padding: 3px 10px;")
        btn_clear.clicked.connect(self.clear_logs)
        header_layout.addWidget(btn_clear)

        layout.addLayout(header_layout)

        # Cuadro de texto para los logs
        self.text_console = QTextEdit()
        self.text_console.setObjectName("logConsole")
        self.text_console.setReadOnly(True)
        self.text_console.setMinimumHeight(140)
        layout.addWidget(self.text_console)

    @Slot()
    def clear_logs(self) -> None:
        self.text_console.clear()

    @Slot()
    def _copy_to_clipboard(self) -> None:
        text = self.text_console.toPlainText()
        if text:
            clipboard = QApplication.clipboard()
            clipboard.setText(text)

    def log(self, message: str, channel: str = "INFO") -> None:
        """Agrega un mensaje formateado a la consola."""
        now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        color_map = {
            "TX": "#0284C7",       # Sky Blue
            "RX": "#059669",       # Emerald Green
            "SYSTEM": "#7C3AED",   # Violet
            "ASIC": "#D97706",     # Amber Dark
            "PASS": "#059669",     # Emerald
            "FAIL": "#DC2626",     # Red
            "ERRATUM": "#D97706",  # Amber/Orange
            "ERROR": "#DC2626",    # Red
            "INFO": "#475569",     # Slate
        }
        color = color_map.get(channel.upper(), "#334155")
        html = (
            f"<span style='color:#94A3B8;'>[{now_str}]</span> "
            f"<b style='color:{color};'>[{channel.upper()}]</b> "
            f"<span style='color:#0F172A;'>{message}</span>"
        )
        self.text_console.append(html)
        if self.chk_autoscroll.isChecked():
            self.text_console.moveCursor(QTextCursor.End)

    def log_transaction(self, record: TransactionRecord) -> None:
        """Registra una transacción del SerialManager con formato detallado."""
        now_str = record.time_str
        if record.direction == "TX":
            hex_part = f" <span style='color:#64748B;'>[HEX: {record.hex_str}]</span>" if record.hex_str else ""
            status_text = f" <b style='color:#DC2626;'>({record.status.value})</b>" if record.status != SerialStatus.OK else ""
            html = (
                f"<span style='color:#94A3B8;'>[{now_str}]</span> "
                f"<b style='color:#0284C7;'>[TX OUT]</b> "
                f"<span style='color:#0F172A;'>{record.text_repr.strip()}{hex_part}</span>"
                f"{status_text}"
            )
        elif record.direction == "RX":
            hex_part = f" <span style='color:#64748B;'>[HEX: {record.hex_str}]</span>" if record.hex_str else ""
            lat_part = f" <span style='color:#64748B;'>({record.latency_ms:.1f} ms)</span>" if record.latency_ms > 0 else ""
            if record.status == SerialStatus.OK:
                html = (
                    f"<span style='color:#94A3B8;'>[{now_str}]</span> "
                    f"<b style='color:#059669;'>[RX IN]</b> "
                    f"<span style='color:#0F172A;'>{record.text_repr.strip()}{hex_part}</span>"
                    f"{lat_part}"
                )
            elif record.status == SerialStatus.NO_RESPONSE:
                html = (
                    f"<span style='color:#94A3B8;'>[{now_str}]</span> "
                    f"<b style='color:#D97706;'>[RX TIMEOUT]</b> "
                    f"<span style='color:#64748B;'>Sin respuesta del dispositivo{lat_part}</span>"
                )
            else:
                html = (
                    f"<span style='color:#94A3B8;'>[{now_str}]</span> "
                    f"<b style='color:#DC2626;'>[RX ERROR]</b> "
                    f"<span style='color:#DC2626;'>{record.status.value}{lat_part}</span>"
                )
        else:  # SYSTEM
            color = "#059669" if record.status == SerialStatus.CONNECTED else "#DC2626"
            html = (
                f"<span style='color:#94A3B8;'>[{now_str}]</span> "
                f"<b style='color:{color};'>[SISTEMA]</b> "
                f"<span style='color:#0F172A;'>{record.text_repr.strip()}</span>"
            )

        self.text_console.append(html)
        if self.chk_autoscroll.isChecked():
            self.text_console.moveCursor(QTextCursor.End)
