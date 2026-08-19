"""
Punto de entrada principal para la aplicación de escritorio STM32 ASIC Runner.
"""

import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow
from gui.styles import LIGHT_THEME_QSS


def main() -> None:
    # Soporte High-DPI
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("STM32 ASIC Testbench & COM Runner")
    app.setOrganizationName("PUCMM / Rafael STM")

    # Aplicar estilos limpios y elegantes (Light Theme)
    app.setStyleSheet(LIGHT_THEME_QSS)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
