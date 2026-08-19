# NUCLEO-STM32F767ZI — ASIC 16-Bit Testbench & COM Runner

Aplicación de escritorio en Python (**PySide6**) diseñada para la comunicación por puerto COM (con la placa NUCLEO-F767ZI) y la simulación visual interactiva de la campaña de pruebas determinística de 37 vectores para el microprocesador/ASIC de 16 bits (según la especificación de `Guia_Pruebas_Microprocesador_16bit_CMSIS_RTOS2.docx`).

---

## 🎯 Características Principales

1. **Comunicación Serial COM No Bloqueante**:
   - Escaneo y selección de puertos COM reales (ST-Link VCP) y simuladores virtuales en memoria.
   - Configuración de baudrate (9600 a 921600 baud, por defecto 115200 8N1).
   - Envío manual en formato ASCII o HEX con atajos rápidos (`START`, `STATUS`, `RESET`, etc.).
   - Registro con marcas de tiempo en milisegundos, bytes exactos transmitidos y respuestas crudas recibidas.
   - Detección transparente de *timeout* ("Sin respuesta") y errores de puerto sin congelar la interfaz ni generar excepciones.

2. **Simulador de Campaña ASIC (37 Vectores)**:
   - Implementación del modelo de referencia de 16 bits (`core/asic_model.py`) con los 37 vectores oficiales del Apéndice B.
   - Operaciones aritméticas y lógicas: ADD, SUB (wraparound de 16 bits), MUL, DIV (división por cero genera `0xFFFF` y `error=1`), NOP, LOAD (erratum de hardware documentado) y STORE.
   - Manejo estricto de selectores de operandos (`din1`, `din2`, `din3` y `feedback`).
   - Regla de no-herencia de error: una operación de feedback posterior a una división por cero tiene `error=0`.
   - Secuencias continuas de feedback sin reinicio entre vectores: 23–25, 26–27, 28–30 y 31–36 (Polinomio de Horner).

3. **Interfaz Gráfica de Usuario Premium (PySide6)**:
   - Tema oscuro moderno (Dark Mode / Slate).
   - Tabla interactiva con columnas: ID, Descripción, CMD, Opcode, D1, D2, D3, Esperado, Simulado, Z, E y Estado.
   - Badges visuales coloreados: `PASS` (Verde), `ERRATUM (PASS)` (Ámbar), `FAIL` (Rojo), `PENDIENTE` (Gris).
   - Controles de ejecución: *Iniciar Campaña Completa*, *Paso a Paso*, *Detener/Pausar*, *Reiniciar* y *Slider de velocidad*.
   - Tarjetas de métricas en tiempo real (Total, Ejecutados, PASS, Errata, FAIL).
   - Consola de logs integrada con auto-scroll y opción de copiado.

---

## 🚀 Requisitos e Instalación

### Requisitos:
- Python 3.10+ (probado en Python 3.13)
- PySide6 >= 6.5.0
- pyserial >= 3.5
- pytest >= 8.0.0

### Instalación de dependencias:
```bash
pip install -r requirements.txt
```

---

## 💻 Ejecución de la Aplicación

Para abrir la interfaz gráfica de usuario:
```bash
python app.py
```

---

## 🧪 Ejecución de la Suite de Pruebas Automatizadas

La suite de pruebas no requiere hardware conectado físicamente y valida todos los resultados esperados:
```bash
pytest -v
```
