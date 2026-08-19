"""
Panel Simplificado y Elegante para la Campaña de Pruebas ASIC (37 Vectores).
"""

from typing import List, Optional
from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from core.asic_model import AsicReferenceModel, VectorExecutionResult
from core.vectors import TestVector, get_default_vectors


class StatBadge(QFrame):
    """Badge de métrica simplificado."""

    def __init__(self, title: str, initial_val: str = "0", color: str = "#2563EB", bg: str = "#EFF6FF", parent: QWidget = None):
        super().__init__(parent)
        self.setStyleSheet(
            f"background-color: {bg}; border: 1px solid #E2E8F0; border-radius: 6px; padding: 4px 10px;"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        lbl_t = QLabel(f"{title}:")
        lbl_t.setStyleSheet("color: #64748B; font-weight: 600; font-size: 12px;")
        layout.addWidget(lbl_t)

        self.lbl_v = QLabel(initial_val)
        self.lbl_value = self.lbl_v
        self.lbl_v.setStyleSheet(f"color: {color}; font-weight: 800; font-size: 14px;")
        layout.addWidget(self.lbl_v)

    def set_value(self, val: str | int) -> None:
        self.lbl_v.setText(str(val))


class CampaignPanel(QWidget):
    """
    Panel central para ejecutar y visualizar las 37 pruebas del ASIC.
    """

    log_requested = Signal(str, str)
    campaign_completed = Signal(int, int, int, int)

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)
        self.model = AsicReferenceModel()
        self.vectors: List[TestVector] = get_default_vectors()
        self.current_index: int = 0
        self.is_running: bool = False
        self.results_by_id: dict[int, VectorExecutionResult] = {}

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_timer_step)

        self._init_ui()
        self._populate_table()
        self._populate_selector()

        # Alias para compatibilidad con tests
        self.card_total = self.badge_total
        self.card_executed = self.badge_executed
        self.card_pass = self.badge_pass
        self.card_errata = self.badge_errata
        self.card_fail = self.badge_fail

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Grupo de Campaña
        group = QGroupBox("🧪 Campaña de Pruebas ASIC (37 Vectores)")
        g_layout = QVBoxLayout(group)
        g_layout.setSpacing(10)

        # Fila 1: Botones de Acción y Selector de Prueba
        action_layout = QHBoxLayout()
        action_layout.setSpacing(10)

        self.btn_run_all = QPushButton("▶ Iniciar Campaña (37 Pruebas)")
        self.btn_run_all.setObjectName("successButton")
        self.btn_run_all.clicked.connect(self.start_campaign)
        action_layout.addWidget(self.btn_run_all)

        action_layout.addSpacing(10)
        action_layout.addWidget(QLabel("O seleccionar una prueba:"))

        self.cmb_test_selector = QComboBox()
        self.cmb_test_selector.setMinimumWidth(320)
        self.cmb_test_selector.currentIndexChanged.connect(self._on_selector_changed)
        action_layout.addWidget(self.cmb_test_selector)

        self.btn_run_specific = QPushButton("Ejecutar")
        self.btn_run_specific.setObjectName("primaryButton")
        self.btn_run_specific.clicked.connect(self._on_run_specific_clicked)
        action_layout.addWidget(self.btn_run_specific)

        self.btn_reset = QPushButton("↺ Limpiar")
        self.btn_reset.clicked.connect(self.reset_campaign)
        action_layout.addWidget(self.btn_reset)

        action_layout.addStretch()
        g_layout.addLayout(action_layout)

        # Fila 2: Métricas de Resultados y Progreso
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(8)

        self.badge_total = StatBadge("Total", "37", "#2563EB", "#EFF6FF")
        self.badge_executed = StatBadge("Evaluadas", "0 / 37", "#4F46E5", "#EEF2FF")
        self.badge_pass = StatBadge("PASS", "0", "#059669", "#ECFDF5")
        self.badge_errata = StatBadge("Erratum", "0", "#D97706", "#FFFBEB")
        self.badge_fail = StatBadge("FAIL", "0", "#DC2626", "#FEF2F2")

        stats_layout.addWidget(self.badge_total)
        stats_layout.addWidget(self.badge_executed)
        stats_layout.addWidget(self.badge_pass)
        stats_layout.addWidget(self.badge_errata)
        stats_layout.addWidget(self.badge_fail)
        stats_layout.addSpacing(15)

        self.prog_bar = QProgressBar()
        self.prog_bar.setRange(0, 37)
        self.prog_bar.setValue(0)
        self.prog_bar.setFormat("%v / 37 (%p%)")
        self.prog_bar.setFixedHeight(24)
        stats_layout.addWidget(self.prog_bar, 1)

        g_layout.addLayout(stats_layout)

        # Fila 3: Tabla de Pruebas
        self.table = QTableWidget()
        self.table.setColumnCount(12)
        headers = [
            "ID",
            "Descripción",
            "CMD",
            "Opcode",
            "D1",
            "D2",
            "D3",
            "Esperado",
            "Obtenido",
            "Z",
            "E",
            "Estado",
        ]
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_table_selection_changed)
        self.table.cellDoubleClicked.connect(self._on_table_double_clicked)
        g_layout.addWidget(self.table)

        layout.addWidget(group)

    def _populate_table(self) -> None:
        """Llena la tabla con las 37 pruebas."""
        self.table.setRowCount(len(self.vectors))
        for row, v in enumerate(self.vectors):
            self.table.setItem(row, 0, QTableWidgetItem(str(v.id)))
            self.table.setItem(row, 1, QTableWidgetItem(v.name))
            self.table.setItem(row, 2, QTableWidgetItem(v.cmd_hex))
            self.table.setItem(row, 3, QTableWidgetItem(v.opcode.label))
            self.table.setItem(row, 4, QTableWidgetItem(str(v.din1)))
            self.table.setItem(row, 5, QTableWidgetItem(str(v.din2)))
            self.table.setItem(row, 6, QTableWidgetItem(str(v.din3)))
            self.table.setItem(row, 7, QTableWidgetItem(v.expected_dout_hex))
            self.table.setItem(row, 8, QTableWidgetItem("-"))
            self.table.setItem(row, 9, QTableWidgetItem(str(v.expected_zero)))
            self.table.setItem(row, 10, QTableWidgetItem(str(v.expected_error)))

            status_item = QTableWidgetItem("PENDIENTE")
            status_item.setTextAlignment(Qt.AlignCenter)
            status_item.setForeground(QColor("#64748B"))
            status_item.setBackground(QColor("#F8FAFC"))
            self.table.setItem(row, 11, status_item)

            for col in range(12):
                if col != 1:
                    item = self.table.item(row, col)
                    if item:
                        item.setTextAlignment(Qt.AlignCenter)

    def _populate_selector(self) -> None:
        """Llena el selector con las 37 pruebas."""
        self.cmb_test_selector.blockSignals(True)
        self.cmb_test_selector.clear()
        for v in self.vectors:
            label = f"[{v.id:02d}] {v.name} ({v.cmd_hex})"
            self.cmb_test_selector.addItem(label, v.id)
        self.cmb_test_selector.blockSignals(False)

    def _on_selector_changed(self, index: int) -> None:
        v_id = self.cmb_test_selector.currentData()
        if v_id is not None and 0 <= v_id < len(self.vectors):
            self.table.blockSignals(True)
            self.table.selectRow(v_id)
            self.table.scrollToItem(self.table.item(v_id, 0))
            self.table.blockSignals(False)

    def _on_table_selection_changed(self) -> None:
        selected_rows = self.table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            self.cmb_test_selector.blockSignals(True)
            self.cmb_test_selector.setCurrentIndex(row)
            self.cmb_test_selector.blockSignals(False)

    def _on_table_double_clicked(self, row: int, col: int) -> None:
        self.execute_specific_vector(row)

    @Slot()
    def _on_run_specific_clicked(self) -> None:
        v_id = self.cmb_test_selector.currentData()
        if v_id is not None:
            self.execute_specific_vector(int(v_id))

    def execute_specific_vector(self, vector_id: int) -> Optional[VectorExecutionResult]:
        """Ejecuta una prueba específica elegida por el usuario."""
        if not (0 <= vector_id < len(self.vectors)):
            return None

        target_vector = self.vectors[vector_id]

        if target_vector.preserve_feedback_before:
            start_id = vector_id
            while start_id > 0 and self.vectors[start_id].preserve_feedback_before:
                start_id -= 1

            self.model.reset()
            result = None
            for step_id in range(start_id, vector_id + 1):
                v = self.vectors[step_id]
                res = self.model.execute_vector(v, auto_manage_reset=False)
                self.results_by_id[v.id] = res
                self._update_row_result(v.id, res)
                result = res
        else:
            self.model.reset()
            result = self.model.execute_vector(target_vector, auto_manage_reset=False)
            self.results_by_id[target_vector.id] = result
            self._update_row_result(target_vector.id, result)

        self._update_stats()
        self.table.selectRow(vector_id)
        self.table.scrollToItem(self.table.item(vector_id, 0))

        tag = "PASS" if result.passed else "FAIL"
        if result.is_erratum:
            tag = "ERRATUM"
        self.log_requested.emit(
            f"Prueba {target_vector.id:02d} [{target_vector.name}]: "
            f"CMD={target_vector.cmd_hex} -> DOUT=0x{result.actual_dout:04X} => {result.status_text}",
            tag,
        )

        return result

    @Slot()
    def start_campaign(self) -> None:
        """Inicia la simulación de toda la campaña."""
        if self.current_index >= len(self.vectors):
            self.reset_campaign()

        self.is_running = True
        self.btn_run_all.setEnabled(False)
        self.btn_run_specific.setEnabled(False)
        self.log_requested.emit("Iniciando campaña de pruebas ASIC (37 vectores)...", "ASIC")
        self.timer.start(35)

    @Slot()
    def reset_campaign(self) -> None:
        """Reinicia los resultados."""
        self.is_running = False
        self.timer.stop()
        self.btn_run_all.setEnabled(True)
        self.btn_run_specific.setEnabled(True)
        self.model.reset()
        self.current_index = 0
        self.results_by_id.clear()
        self._populate_table()
        self._update_stats()
        self.prog_bar.setValue(0)
        self.log_requested.emit("Resultados de pruebas reiniciados.", "SYSTEM")

    @Slot()
    def step_forward(self) -> Optional[VectorExecutionResult]:
        """Ejecuta un solo vector secuencial."""
        if self.current_index >= len(self.vectors):
            return None

        vector = self.vectors[self.current_index]

        if not vector.preserve_feedback_before:
            self.model.reset()

        result = self.model.execute_vector(vector, auto_manage_reset=False)
        self.results_by_id[vector.id] = result

        self._update_row_result(self.current_index, result)
        self.current_index += 1

        self._update_stats()
        self.prog_bar.setValue(self.current_index)
        self.table.selectRow(self.current_index - 1)
        self.table.scrollToItem(self.table.item(self.current_index - 1, 0))

        tag = "PASS" if result.passed else "FAIL"
        if result.is_erratum:
            tag = "ERRATUM"
        self.log_requested.emit(
            f"Vector {vector.id:02d} [{vector.name}]: DOUT=0x{result.actual_dout:04X} => {result.status_text}",
            tag,
        )

        if self.current_index >= len(self.vectors):
            self._on_campaign_completed()

        return result

    def _on_timer_step(self) -> None:
        if self.current_index < len(self.vectors):
            self.step_forward()
        else:
            self.timer.stop()

    def _update_row_result(self, row: int, res: VectorExecutionResult) -> None:
        """Actualiza visualmente una fila."""
        item_sim = QTableWidgetItem(f"0x{res.actual_dout:04X}")
        item_sim.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row, 8, item_sim)

        item_z = QTableWidgetItem(str(res.actual_zero))
        item_z.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row, 9, item_z)

        item_e = QTableWidgetItem(str(res.actual_error))
        item_e.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row, 10, item_e)

        item_status = QTableWidgetItem(res.status_text)
        item_status.setTextAlignment(Qt.AlignCenter)
        font = QFont()
        font.setBold(True)
        item_status.setFont(font)

        if res.is_erratum and res.passed:
            item_status.setForeground(QColor("#92400E"))
            item_status.setBackground(QColor("#FEF3C7"))
        elif res.passed:
            item_status.setForeground(QColor("#15803D"))
            item_status.setBackground(QColor("#DCFCE7"))
        else:
            item_status.setForeground(QColor("#991B1B"))
            item_status.setBackground(QColor("#FEE2E2"))

        self.table.setItem(row, 11, item_status)

    def _update_stats(self) -> None:
        total = len(self.vectors)
        executed_count = len(self.results_by_id)
        passes = sum(1 for r in self.results_by_id.values() if r.passed and not r.is_erratum)
        errata = sum(1 for r in self.results_by_id.values() if r.passed and r.is_erratum)
        fails = sum(1 for r in self.results_by_id.values() if not r.passed)

        self.badge_total.set_value(total)
        self.badge_executed.set_value(f"{executed_count} / {total}")
        self.badge_pass.set_value(passes)
        self.badge_errata.set_value(errata)
        self.badge_fail.set_value(fails)

    def _on_campaign_completed(self) -> None:
        self.is_running = False
        self.timer.stop()
        self.btn_run_all.setEnabled(True)
        self.btn_run_specific.setEnabled(True)

        total = len(self.vectors)
        passes = sum(1 for r in self.results_by_id.values() if r.passed and not r.is_erratum)
        errata = sum(1 for r in self.results_by_id.values() if r.passed and r.is_erratum)
        fails = sum(1 for r in self.results_by_id.values() if not r.passed)

        summary_msg = (
            f"🎉 Campaña finalizada: {passes + errata}/{total} PASS (Erratum: {errata}) | {fails} FAIL"
        )
        self.log_requested.emit(summary_msg, "SYSTEM")
        self.campaign_completed.emit(total, passes + errata, fails, errata)
