"""
Pruebas automatizadas de comunicación COM (basadas en resultados y desacopladas).

Criterios cubiertos:
- Envío de bytes exactos por el puerto.
- Recepción fiel de datos crudos sin interpretar de más ni fallar ante formatos arbitrarios.
- Manejo de timeout / sin respuesta sin bloquear ni colapsar la aplicación.
- Comportamiento resiliente ante errores de puerto o desconexión.
"""

import pytest
from core.serial_manager import (
    SerialManager,
    SerialStatus,
    VirtualResponderMode,
    VirtualSerialTransport,
)


def test_serial_opens_and_sends_exact_bytes():
    """
    Verifica que al enviar un comando por el puerto, los bytes exactos
    salen y son registrados en la transacción.
    """
    manager = SerialManager()
    connected = manager.connect_virtual(
        name="TEST-COM",
        mode=VirtualResponderMode.ECHO,
        response_delay=0.0,
    )
    assert connected is True
    assert manager.is_connected is True

    test_payloads = [
        b"START\r\n",
        b"\x08\x0A\x14\x00",
        b"STATUS",
        b"\xFF\xFE\xFD\xFC\x00\x01\x02",
        "RUN_CAMPAIGN_37".encode("utf-8"),
    ]

    for payload in test_payloads:
        tx_rec, rx_rec = manager.send_raw(payload, timeout=0.1)

        # Verificación del resultado: los bytes exactos salieron
        assert tx_rec.raw_bytes == payload
        assert tx_rec.status == SerialStatus.OK
        assert tx_rec.direction == "TX"

    manager.disconnect()
    assert manager.is_connected is False


def test_serial_receives_arbitrary_raw_response_without_failing():
    """
    Verifica que cualquier respuesta que llegue del otro extremo
    se registre como datos crudos sin fallar ante formatos inesperados.
    """
    custom_responses = [
        b"ACK\r\n",
        b"ERROR: BAD_COMMAND 0x99",
        b"\x00\x00\xFF\xAA\x55",
        b"Custom firmware log: [INFO] Ready cycle 3, clock 10kHz",
        b"\xDE\xAD\xBE\xEF\xCA\xFE",
    ]

    for expected_resp in custom_responses:
        manager = SerialManager()
        manager.connect_virtual(
            name="TEST-RAW-RECEIVER",
            mode=VirtualResponderMode.CUSTOM,
            response_delay=0.001,
            custom_responder=lambda data, r=expected_resp: r,
        )

        tx_rec, rx_rec = manager.send_raw(b"PING", timeout=0.1)

        # Verificación del resultado: se recibió la respuesta cruda exacta
        assert rx_rec is not None
        assert rx_rec.raw_bytes == expected_resp
        assert rx_rec.status == SerialStatus.OK
        assert rx_rec.direction == "RX"

        manager.disconnect()


def test_serial_no_response_does_not_hang_or_crash():
    """
    Verifica que si no hay respuesta del otro extremo, la app no se congela:
    reporta 'NO_RESPONSE' y continúa operativa para el siguiente envío.
    """
    manager = SerialManager()
    manager.connect_virtual(
        name="TEST-SILENT-PORT",
        mode=VirtualResponderMode.NO_RESPONSE,
        response_delay=0.05,
    )

    # 1. Enviar comando cuando nadie responde
    tx_rec, rx_rec = manager.send_raw(b"HELLO_DUT", timeout=0.05)

    # Verificación del resultado: TX fue exitoso, RX indica sin respuesta sin colgarse
    assert tx_rec.status == SerialStatus.OK
    assert rx_rec is not None
    assert rx_rec.status == SerialStatus.NO_RESPONSE
    assert rx_rec.raw_bytes == b""

    # 2. La app sigue operativa y puede procesar otro comando inmediatamente
    tx_rec2, rx_rec2 = manager.send_raw(b"SECOND_ATTEMPT", timeout=0.05)
    assert tx_rec2.status == SerialStatus.OK
    assert rx_rec2.status == SerialStatus.NO_RESPONSE

    manager.disconnect()


def test_serial_disconnected_port_reports_error_cleanly():
    """
    Verifica que intentar enviar por un puerto desconectado produce
    un estado de error de puerto limpio sin excepciones no controladas.
    """
    manager = SerialManager()
    assert manager.is_connected is False

    tx_rec, rx_rec = manager.send_raw(b"LOST_PACKET", timeout=0.05)
    assert tx_rec.status == SerialStatus.PORT_ERROR
    assert rx_rec is None
