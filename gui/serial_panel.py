"""
Panel de Conexión y Control del Puerto COM Real con Detección Automática y Lista Desplegada de Comandos.
"""

from PySide6.QtCore import Qt, Signal, Slot, QThread, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from core.serial_manager import (
    SerialManager,
    SerialStatus,
    TransactionRecord,
    VirtualResponderMode,
)


class SerialWorker(QThread):
    """Hilo secundario para enviar datos seriales sin congelar la GUI."""

    finished_tx = Signal(object, object)

    def __init__(self, serial_mgr: SerialManager, payload: bytes, timeout: float = 0.5) -> None:
        super().__init__()
        self.serial_mgr = serial_mgr
        self.payload = payload
        self.timeout = timeout

    def run(self) -> None:
        tx, rx = self.serial_mgr.send_raw(self.payload, timeout=self.timeout)
        self.finished_tx.emit(tx, rx)


# Catálogo de comandos COM disponibles
PREDEFINED_COM_COMMANDS = [
    ("START", "START", "Iniciar firmware / sesión de evaluación"),
    ("STATUS", "STATUS", "Consultar estado actual del DUT y microcontrolador"),
    ("STOP", "STOP", "Detener ejecución actual en el firmware"),
    ("RESET", "RESET", "Reinicio general de registros y periféricos"),
    ("FREQ 10000", "FREQ 10000", "Configurar frecuencia de reloj a 10 kHz"),
    ("RUN 37", "RUN 37", "Ejecutar campaña completa de 37 vectores"),
    ("PING", "PING", "Comprobación básica de eco y enlace"),
    ("Vector 0 (Hex)", "08 0A 14 00", "Trama hexadecimal del vector 0 (ADD 10+20)"),
]


class SerialPanel(QWidget):
    """
    Panel de conexión COM con detección automática, entrada manual de puerto
    y lista desplegada de comandos.
    """

    transaction_recorded = Signal(TransactionRecord)
    status_changed = Signal(str, bool)

    def __init__(self, serial_mgr: SerialManager, parent: QWidget = None) -> None:
        super().__init__(parent)
        self.serial_mgr = serial_mgr
        self.serial_mgr.add_listener(self._on_serial_transaction)
        self._current_worker: SerialWorker = None

        self._init_ui()
        self.refresh_ports()

        # Temporizador de auto-escaneo cada 2.5 segundos para detectar placas USB al conectarlas
        self.scan_timer = QTimer(self)
        self.scan_timer.timeout.connect(self._auto_scan_ports)
        self.scan_timer.start(2500)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        conn_group = QGroupBox("🔌 Puerto COM (STM32 NUCLEO-F767ZI)")
        conn_layout = QVBoxLayout(conn_group)
        conn_layout.setSpacing(8)

        # Fila 1: Selección / Entrada de Puerto y Conexión
        row_conn = QHBoxLayout()
        row_conn.setSpacing(8)

        row_conn.addWidget(QLabel("Puerto COM:"))

        self.cmb_ports = QComboBox()
        self.cmb_ports.setEditable(True)
        self.cmb_ports.setMinimumWidth(280)
        if self.cmb_ports.lineEdit():
            self.cmb_ports.lineEdit().setPlaceholderText("Ej: COM3, COM4 o selecciona...")
        row_conn.addWidget(self.cmb_ports)

        self.btn_refresh = QPushButton("🔄 Refrescar")
        self.btn_refresh.setToolTip("Buscar puertos COM conectados ahora")
        self.btn_refresh.clicked.connect(self.refresh_ports)
        row_conn.addWidget(self.btn_refresh)

        self.btn_connect = QPushButton("Conectar")
        self.btn_connect.setObjectName("primaryButton")
        self.btn_connect.setMinimumWidth(100)
        self.btn_connect.clicked.connect(self._toggle_connection)
        row_conn.addWidget(self.btn_connect)

        self.lbl_status = QLabel("DESCONECTADO")
        self.lbl_status.setStyleSheet(
            "background-color: #F1F5F9; color: #64748B; font-weight: 700; "
            "padding: 5px 12px; border-radius: 6px; border: 1px solid #CBD5E1; font-size: 11px;"
        )
        row_conn.addWidget(self.lbl_status)

        row_conn.addStretch()
        conn_layout.addLayout(row_conn)

        # Fila 2: Lista Desplegada de Opciones de Comandos COM
        lbl_list = QLabel("✉️ Comandos COM Disponibles (Doble clic para enviar o presiona el botón):")
        lbl_list.setStyleSheet("color: #1E293B; font-weight: 700; font-size: 12px;")
        conn_layout.addWidget(lbl_list)

        self.list_commands = QListWidget()
        self.list_commands.setFixedHeight(110)
        self.list_commands.setStyleSheet(
            "QListWidget { background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 6px; padding: 2px; }"
            "QListWidget::item { padding: 4px 8px; border-bottom: 1px solid #F1F5F9; border-radius: 4px; font-size: 12px; }"
            "QListWidget::item:selected { background-color: #EFF6FF; color: #1D4ED8; font-weight: 700; }"
            "QListWidget::item:hover { background-color: #F8FAFC; }"
        )

        for title, raw_cmd, desc in PREDEFINED_COM_COMMANDS:
            item = QListWidgetItem(f"▶  {title:<18} — {desc}")
            item.setData(Qt.UserRole, raw_cmd)
            self.list_commands.addItem(item)

        self.list_commands.itemDoubleClicked.connect(self._on_list_double_clicked)
        conn_layout.addWidget(self.list_commands)

        # Fila 3: Acciones de Envío
        row_send = QHBoxLayout()
        row_send.setSpacing(8)

        self.btn_send_selected = QPushButton("▶ Enviar Comando Seleccionado")
        self.btn_send_selected.setObjectName("primaryButton")
        self.btn_send_selected.clicked.connect(self.send_selected_command)
        row_send.addWidget(self.btn_send_selected)

        row_send.addSpacing(10)
        row_send.addWidget(QLabel("Comando Manual:"))

        self.txt_manual = QLineEdit()
        self.txt_manual.setPlaceholderText("Escribe otro comando personalizado...")
        self.txt_manual.returnPressed.connect(self.send_manual_command)
        row_send.addWidget(self.txt_manual, 1)

        # Alias para compatibilidad con tests
        self.txt_command = self.txt_manual

        self.btn_send_manual = QPushButton("Enviar")
        self.btn_send_manual.clicked.connect(self.send_manual_command)
        row_send.addWidget(self.btn_send_manual)

        conn_layout.addLayout(row_send)
        layout.addWidget(conn_group)

        if self.list_commands.count() > 0:
            self.list_commands.setCurrentRow(0)

    def _auto_scan_ports(self) -> None:
        """Auto-escaneo periódico no destructivo si no estamos conectados."""
        if not self.serial_mgr.is_connected:
            real_ports = self.serial_mgr.list_available_ports()
            current_text = self.cmb_ports.currentText().strip()
            # Si se detectan puertos nuevos, refrescar lista
            if real_ports and self.cmb_ports.count() <= 1:
                self.refresh_ports()
                if current_text:
                    self.cmb_ports.setCurrentText(current_text)

    @Slot()
    def refresh_ports(self) -> None:
        """Detecta y lista los puertos COM reales del sistema y permite entrada manual."""
        current_text = self.cmb_ports.currentText().strip()
        current_data = self.cmb_ports.currentData()
        self.cmb_ports.clear()

        real_ports = self.serial_mgr.list_available_ports()

        if real_ports:
            for p in real_ports:
                dev = p["device"]
                desc = p["description"]
                self.cmb_ports.addItem(f"{dev} — {desc}", dev)
        else:
            # Si no hay puertos físicos detectados, sugerir opciones comunes
            self.cmb_ports.addItem("COM3 (Escribe o selecciona)", "COM3")
            self.cmb_ports.addItem("COM4 (Escribe o selecciona)", "COM4")
            self.cmb_ports.addItem("COM1", "COM1")
            self.cmb_ports.addItem("COM2", "COM2")

        # Opción virtual para pruebas sin hardware
        self.cmb_ports.addItem("🛠️ [VIRTUAL] Modo Prueba Offline (Echo)", "VIRTUAL_ECHO")

        if current_data is not None:
            idx = self.cmb_ports.findData(current_data)
            if idx >= 0:
                self.cmb_ports.setCurrentIndex(idx)
        elif current_text:
            self.cmb_ports.setCurrentText(current_text)

    @Slot()
    def _toggle_connection(self) -> None:
        if self.serial_mgr.is_connected:
            self.serial_mgr.disconnect()
            self._update_connection_ui(False, "DESCONECTADO")
        else:
            port_text = self.cmb_ports.currentText().strip()
            port_data = self.cmb_ports.currentData()

            target_port = str(port_data) if port_data else port_text

            if not target_port:
                return

            if target_port == "VIRTUAL_ECHO" or target_port.startswith("VIRTUAL"):
                success = self.serial_mgr.connect_virtual(
                    name="VIRTUAL (ECHO)",
                    mode=VirtualResponderMode.ECHO,
                    response_delay=0.02,
                )
            else:
                success = self.serial_mgr.connect_real(port=target_port, baudrate=115200, timeout=0.5)

            if success:
                port_label = self.serial_mgr.port_name
                self._update_connection_ui(True, f"CONECTADO ({port_label})")
            else:
                self._update_connection_ui(False, "ERROR DE CONEXIÓN")

    def _update_connection_ui(self, connected: bool, text: str) -> None:
        if connected:
            self.btn_connect.setText("Desconectar")
            self.btn_connect.setObjectName("dangerButton")
            self.lbl_status.setText(text)
            self.lbl_status.setStyleSheet(
                "background-color: #DCFCE7; color: #15803D; font-weight: 700; "
                "padding: 5px 12px; border-radius: 6px; border: 1px solid #86EFAC; font-size: 11px;"
            )
        else:
            self.btn_connect.setText("Conectar")
            self.btn_connect.setObjectName("primaryButton")
            self.lbl_status.setText(text)
            self.lbl_status.setStyleSheet(
                "background-color: #F1F5F9; color: #64748B; font-weight: 700; "
                "padding: 5px 12px; border-radius: 6px; border: 1px solid #CBD5E1; font-size: 11px;"
            )

        self.btn_connect.style().unpolish(self.btn_connect)
        self.btn_connect.style().polish(self.btn_connect)
        self.status_changed.emit(text, connected)

    def _send_payload(self, text: str) -> None:
        if not text:
            return

        if text.startswith("0x") or (all(c in "0123456789abcdefABCDEF " for c in text.replace(",", " ")) and len(text) > 4):
            cleaned = text.replace("0x", "").replace(",", " ").replace(";", " ")
            try:
                payload = bytes.fromhex(cleaned)
            except ValueError:
                payload = (text + "\r\n").encode("utf-8")
        else:
            payload = (text + "\r\n").encode("utf-8")

        self.btn_send_selected.setEnabled(False)
        self.btn_send_manual.setEnabled(False)

        self._current_worker = SerialWorker(self.serial_mgr, payload, timeout=0.5)
        self._current_worker.finished_tx.connect(self._on_tx_finished)
        self._current_worker.start()

    @Slot()
    def send_selected_command(self) -> None:
        """Envía el comando seleccionado en la lista desplegada."""
        item = self.list_commands.currentItem()
        if item:
            cmd_val = item.data(Qt.UserRole)
            self._send_payload(cmd_val)

    def _on_list_double_clicked(self, item: QListWidgetItem) -> None:
        """Doble clic en un comando de la lista lo envía inmediatamente."""
        cmd_val = item.data(Qt.UserRole)
        self._send_payload(cmd_val)

    @Slot()
    def send_manual_command(self) -> None:
        """Envía el comando escrito en el cuadro manual."""
        text = self.txt_manual.text().strip()
        self._send_payload(text)

    @Slot(object, object)
    def _on_tx_finished(self, tx_rec, rx_rec) -> None:
        self.btn_send_selected.setEnabled(True)
        self.btn_send_manual.setEnabled(True)

    def _on_serial_transaction(self, record: TransactionRecord) -> None:
        self.transaction_recorded.emit(record)
