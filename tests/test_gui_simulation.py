"""
Pruebas automatizadas de la Interfaz Gráfica (PySide6), panel COM y flujo de campaña.

Criterios cubiertos:
- La GUI muestra el progreso y resumen final (Total: 37, PASS: 37, FAIL: 0).
- La tabla de vectores se actualiza fila por fila con DOUT, Z, E y estado visual.
- Selección y ejecución de pruebas específicas individuales desde el listado/selector.
- El panel serial contiene la lista desplegada de comandos COM y envía el comando seleccionado.
- Toda la suite corre en modo headless sin requerir pantalla física ni hardware.
"""

import sys
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from gui.campaign_panel import CampaignPanel
from gui.log_panel import LogPanel
from gui.main_window import MainWindow
from gui.serial_panel import SerialPanel
from core.serial_manager import SerialManager, VirtualResponderMode


@pytest.fixture(scope="session")
def qapp():
    """Fixture de QApplication para pruebas de PySide6."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_gui_campaign_simulation_completes_all_vectors(qapp):
    """
    Verifica que la ejecución de la campaña en la interfaz gráfica
    recorra los 37 vectores, actualice el progreso al 100% y reporte
    el resumen con 37 PASS (incluyendo el Erratum) y 0 FAIL.
    """
    panel = CampaignPanel()

    assert panel.card_total.lbl_value.text() == "37"
    assert panel.prog_bar.value() == 0

    # Ejecutar paso a paso hasta el final
    for i in range(37):
        res = panel.step_forward()
        assert res is not None
        assert res.passed is True
        assert panel.prog_bar.value() == i + 1

    # Verificación de resultados finales en la interfaz
    assert panel.prog_bar.value() == 37
    assert panel.card_executed.lbl_value.text() == "37 / 37"
    assert panel.card_pass.lbl_value.text() == "36"
    assert panel.card_errata.lbl_value.text() == "1"
    assert panel.card_fail.lbl_value.text() == "0"

    # Verificar que el vector 20 tenga badge de Erratum
    status_item_v20 = panel.table.item(20, 11)
    assert status_item_v20 is not None
    assert "ERRATUM" in status_item_v20.text()

    # Verificar que la tabla contenga los valores simulados en las 37 filas
    for row in range(37):
        dout_item = panel.table.item(row, 8)
        assert dout_item is not None
        assert dout_item.text() != "-"


def test_gui_execute_specific_vector_from_selector(qapp):
    """
    Verifica que seleccionar y ejecutar una prueba específica desde el listado
    calcule y actualice únicamente esa fila y actualice las métricas.
    """
    panel = CampaignPanel()

    # 1. Comprobar que el selector contiene los 37 vectores
    assert panel.cmb_test_selector.count() == 37

    # 2. Ejecutar la prueba específica 15 (DIV by zero 100/0)
    res_15 = panel.execute_specific_vector(15)
    assert res_15 is not None
    assert res_15.actual_dout == 0xFFFF
    assert res_15.actual_error == 1
    assert res_15.actual_zero == 0
    assert res_15.passed is True

    # Verificar celda en la tabla
    assert panel.table.item(15, 8).text() == "0xFFFF"
    assert panel.table.item(15, 10).text() == "1"
    assert panel.table.item(15, 11).text() == "PASS"

    # Verificar que otras pruebas no evaluadas sigan vacías
    assert panel.table.item(0, 8).text() == "-"
    assert panel.card_executed.lbl_value.text() == "1 / 37"

    # 3. Ejecutar la prueba específica 20 (LOAD Erratum)
    res_20 = panel.execute_specific_vector(20)
    assert res_20 is not None
    assert res_20.is_erratum is True
    assert "ERRATUM" in panel.table.item(20, 11).text()
    assert panel.card_errata.lbl_value.text() == "1"

    # 4. Ejecutar la prueba específica 25 (Secuencia Feedback)
    res_25 = panel.execute_specific_vector(25)
    assert res_25 is not None
    assert res_25.actual_dout == 70  # 0x0046
    assert panel.table.item(25, 8).text() == "0x0046"


def test_gui_campaign_reset_cleans_state(qapp):
    """
    Verifica que reiniciar la campaña limpie la tabla, el progreso y las métricas.
    """
    panel = CampaignPanel()

    # Ejecutar 5 pasos
    for _ in range(5):
        panel.step_forward()

    assert panel.prog_bar.value() == 5
    assert panel.card_executed.lbl_value.text() == "5 / 37"

    # Reiniciar
    panel.reset_campaign()

    assert panel.prog_bar.value() == 0
    assert panel.current_index == 0
    assert len(panel.results_by_id) == 0
    assert panel.card_executed.lbl_value.text() == "0 / 37"
    assert panel.card_pass.lbl_value.text() == "0"
    assert panel.table.item(0, 8).text() == "-"


def test_gui_main_window_integration(qapp):
    """
    Verifica la integración completa de MainWindow: conexión serial virtual,
    lista desplegada de comandos COM, envío y registro en el panel de logs.
    """
    win = MainWindow()

    # 1. Conectar simulador virtual directamente al gestor
    win.serial_mgr.connect_virtual("VIRTUAL_TEST", VirtualResponderMode.ECHO)
    qapp.processEvents()
    assert win.serial_mgr.is_connected is True

    # 2. Verificar que la lista desplegada de comandos COM contenga las opciones
    assert win.serial_panel.list_commands.count() >= 7

    # 3. Seleccionar y enviar el primer comando de la lista (START)
    win.serial_panel.list_commands.setCurrentRow(0)
    win.serial_panel.send_selected_command()

    if win.serial_panel._current_worker:
        win.serial_panel._current_worker.wait(1000)
    qapp.processEvents()

    # 4. Verificar que el log console recibió los eventos
    log_text = win.log_panel.text_console.toPlainText()
    assert "Simulador virtual activo" in log_text or "START" in log_text

    # 5. Desconectar
    win.serial_mgr.disconnect()
    qapp.processEvents()
    assert win.serial_mgr.is_connected is False
