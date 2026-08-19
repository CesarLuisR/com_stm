"""
Ventana Principal de la Aplicación (PySide6).
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)
from core.serial_manager import SerialManager, TransactionRecord
from gui.campaign_panel import CampaignPanel
from gui.log_panel import LogPanel
from gui.serial_panel import SerialPanel


class MainWindow(QMainWindow):
    """
    Ventana principal que integra el panel de conexión serial,
    el simulador visual de campaña de pruebas ASIC y la consola de logs.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("STM32 NUCLEO-F767ZI — ASIC 16-Bit Testbench & COM Runner")
        self.resize(1180, 840)
        self.setMinimumSize(950, 680)

        # Gestor de comunicaciones
        self.serial_mgr = SerialManager()

        self._init_ui()
        self._setup_connections()

    def _init_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Splitter vertical principal
        splitter = QSplitter(Qt.Vertical)
        splitter.setHandleWidth(4)

        # Contenedor superior (Serial + Campaña)
        top_container = QWidget()
        top_layout = QVBoxLayout(top_container)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(10)

        # 1. Panel Serial
        self.serial_panel = SerialPanel(self.serial_mgr)
        top_layout.addWidget(self.serial_panel)

        # 2. Panel de Campaña ASIC
        self.campaign_panel = CampaignPanel()
        top_layout.addWidget(self.campaign_panel)

        splitter.addWidget(top_container)

        # 3. Panel de Logs inferior
        self.log_panel = LogPanel()
        splitter.addWidget(self.log_panel)

        # Proporción inicial del splitter: 75% arriba, 25% abajo
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter)

        # Barra de estado
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.lbl_status_left = QLabel("Listo | Modo Simulación y Enlace COM preparados")
        self.lbl_status_right = QLabel("DUT: CPU 16-Bit QFN64 | Guía CMSIS-RTOS2 v1.0")
        self.lbl_status_right.setStyleSheet("color: #94A3B8; font-size: 11px; margin-right: 12px;")

        self.status_bar.addWidget(self.lbl_status_left, 1)
        self.status_bar.addPermanentWidget(self.lbl_status_right)

    def _setup_connections(self) -> None:
        # Enrutar transacciones seriales al panel de logs
        self.serial_panel.transaction_recorded.connect(self._on_serial_transaction)
        self.serial_panel.status_changed.connect(self._on_serial_status_changed)

        # Enrutar logs de la campaña al panel de logs
        self.campaign_panel.log_requested.connect(self.log_panel.log)
        self.campaign_panel.campaign_completed.connect(self._on_campaign_completed)

        # Log inicial de bienvenida
        self.log_panel.log("Aplicación iniciada exitosamente.", "SYSTEM")
        self.log_panel.log(
            "Cargados 37 vectores de prueba determinísticos (Apéndice B, Guía CMSIS-RTOS2).",
            "ASIC",
        )

    def _on_serial_transaction(self, record: TransactionRecord) -> None:
        self.log_panel.log_transaction(record)

    def _on_serial_status_changed(self, text: str, connected: bool) -> None:
        self.lbl_status_left.setText(f"Estado Serial: {text}")

    def _on_campaign_completed(self, total: int, passes: int, fails: int, errata: int) -> None:
        self.lbl_status_left.setText(
            f"Campaña Finalizada: {passes}/{total} PASS (Erratum: {errata}) | {fails} FAIL"
        )

    def closeEvent(self, event) -> None:
        """Cierre seguro del puerto serial."""
        if self.serial_mgr.is_connected:
            self.serial_mgr.disconnect()
        event.accept()
