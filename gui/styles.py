"""
Estilos y tema visual ultra elegante, limpio y moderno con fondo blanco (Light Mode).
"""

LIGHT_THEME_QSS = """
/* === Paleta Global Clean Light === */
QWidget {
    background-color: #F8FAFC;
    color: #0F172A;
    font-family: "Segoe UI", "Inter", -apple-system, BlinkMacSystemFont, "Roboto", sans-serif;
    font-size: 13px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}

/* === Ventana Principal & Contenedores === */
QMainWindow {
    background-color: #F8FAFC;
}

QFrame#cardFrame, QWidget#cardWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    margin-top: 14px;
    padding-top: 18px;
    padding-left: 14px;
    padding-right: 14px;
    padding-bottom: 14px;
    font-weight: 700;
    color: #1E293B;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 2px 10px;
    color: #2563EB;
    background-color: #EFF6FF;
    border: 1px solid #DBEAFE;
    border-radius: 5px;
    font-size: 12px;
}

/* === Botones Modernos y Elegantes === */
QPushButton {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 600;
    min-height: 22px;
}

QPushButton:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
    color: #0F172A;
}

QPushButton:pressed {
    background-color: #E2E8F0;
}

QPushButton:disabled {
    background-color: #F8FAFC;
    color: #94A3B8;
    border-color: #E2E8F0;
}

/* Botón Primario (Azul Indigo Elegante) */
QPushButton#primaryButton {
    background-color: #2563EB;
    border: 1px solid #1D4ED8;
    color: #FFFFFF;
}

QPushButton#primaryButton:hover {
    background-color: #1D4ED8;
    border-color: #1E40AF;
}

QPushButton#primaryButton:pressed {
    background-color: #1E40AF;
}

/* Botón Éxito (Esmeralda) */
QPushButton#successButton {
    background-color: #059669;
    border: 1px solid #047857;
    color: #FFFFFF;
}

QPushButton#successButton:hover {
    background-color: #047857;
    border-color: #065F46;
}

/* Botón Peligro (Rojo Coral) */
QPushButton#dangerButton {
    background-color: #DC2626;
    border: 1px solid #B91C1C;
    color: #FFFFFF;
}

QPushButton#dangerButton:hover {
    background-color: #B91C1C;
    border-color: #991B1B;
}

/* Botón Acento (Púrpura/Indigo para selección específica) */
QPushButton#accentButton {
    background-color: #4F46E5;
    border: 1px solid #4338CA;
    color: #FFFFFF;
}

QPushButton#accentButton:hover {
    background-color: #4338CA;
    border-color: #3730A3;
}

/* === Entradas de Texto, Combos & SpinBoxes === */
QLineEdit, QComboBox, QSpinBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 12px;
    color: #0F172A;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #2563EB;
    background-color: #FFFFFF;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border-left-width: 0px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    selection-background-color: #EFF6FF;
    selection-color: #1D4ED8;
    color: #0F172A;
    padding: 6px;
    border-radius: 6px;
}

/* === Tablas con Estilo Limpio === */
QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    gridline-color: #F1F5F9;
    alternate-background-color: #F8FAFC;
    color: #1E293B;
}

QTableWidget::item {
    padding: 6px 8px;
    border-bottom: 1px solid #F1F5F9;
}

QTableWidget::item:selected {
    background-color: #EFF6FF;
    color: #1E40AF;
    font-weight: 600;
}

QHeaderView::section {
    background-color: #F1F5F9;
    color: #475569;
    padding: 8px;
    border: none;
    border-bottom: 2px solid #CBD5E1;
    font-weight: 700;
    font-size: 12px;
}

/* === Barra de Progreso === */
QProgressBar {
    background-color: #EEF2F6;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    text-align: center;
    color: #1E293B;
    font-weight: 700;
    height: 22px;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3B82F6, stop:1 #2563EB);
    border-radius: 7px;
}

/* === Consola de Logs Limpia === */
QTextEdit#logConsole {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    color: #1E293B;
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 12px;
    line-height: 1.45;
    padding: 10px;
}

/* === Scrollbars Minimalistas === */
QScrollBar:vertical {
    background: #F8FAFC;
    width: 8px;
    margin: 0px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 24px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background: #F8FAFC;
    height: 8px;
    margin: 0px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal {
    background: #CBD5E1;
    min-width: 24px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal:hover {
    background: #94A3B8;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* === Tooltips === */
QToolTip {
    background-color: #1E293B;
    color: #FFFFFF;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 12px;
}

/* === Slider === */
QSlider::groove:horizontal {
    height: 6px;
    background: #E2E8F0;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #2563EB;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #2563EB;
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}

/* === Status Bar === */
QStatusBar {
    background-color: #FFFFFF;
    border-top: 1px solid #E2E8F0;
    color: #64748B;
}

/* Radio Buttons & Checkboxes */
QRadioButton, QCheckBox {
    spacing: 6px;
    color: #334155;
    font-weight: 500;
}

QRadioButton::indicator, QCheckBox::indicator {
    width: 16px;
    height: 16px;
}
"""
