"""
Pruebas automatizadas del motor de simulación ASIC de 16 bits.

Criterios cubiertos:
- Recorrido y validación exacta de los 37 vectores determinísticos.
- Comportamiento aritmético de cada opcode (ADD, SUB wrap, MUL, DIV, NOP, LOAD erratum, STORE).
- Casos frontera: división por cero (0xFFFF, error=1), SUB con underflow, Z flag.
- No-herencia de error: operación de feedback tras división por cero produce error=0.
- Propagación de feedback entre secuencias continuas (23-25, 26-27, 28-30, 31-36).
"""

import pytest
from core.asic_model import AsicReferenceModel
from core.vectors import (
    OFFICIAL_37_VECTORS,
    Opcode,
    get_default_vectors,
    extract_vectors_from_docx,
)


def test_all_37_vectors_pass_in_campaign():
    """
    Verifica que la ejecución de la campaña de 37 vectores calcule los resultados
    esperados para cada uno de ellos y todos finalicen en PASS (incluyendo el erratum 20).
    """
    model = AsicReferenceModel()
    vectors = get_default_vectors()

    assert len(vectors) == 37

    results = model.run_campaign(vectors)
    assert len(results) == 37

    pass_count = 0
    erratum_count = 0
    fail_count = 0

    for res in results:
        v = res.vector
        assert res.actual_dout == v.expected_dout, f"Falla en vector {v.id} ({v.name}): DOUT={hex(res.actual_dout)} != {hex(v.expected_dout)}"
        assert res.actual_zero == v.expected_zero, f"Falla en vector {v.id} ({v.name}): Z={res.actual_zero} != {v.expected_zero}"
        assert res.actual_error == v.expected_error, f"Falla en vector {v.id} ({v.name}): E={res.actual_error} != {v.expected_error}"
        assert res.passed is True

        if v.is_erratum:
            erratum_count += 1
        else:
            pass_count += 1

    assert pass_count == 36
    assert erratum_count == 1
    assert fail_count == 0


def test_add_opcode_boundary_cases():
    """Verifica sumas estándar, con carry y resultado cero."""
    model = AsicReferenceModel()

    # 1. Suma estándar: din1(10) + din2(20) = 30 (0x001E)
    # cmd: muxA=din1 (00), muxB=din2 (01), op=ADD (000) -> 0b00001000 = 0x08
    step = model.execute_raw(0x08, 10, 20, 0)
    assert step.dout == 0x001E
    assert step.zero == 0
    assert step.error == 0

    # 2. Suma con carry: din1(200) + din2(100) = 300 (0x012C)
    step = model.execute_raw(0x08, 200, 100, 0)
    assert step.dout == 0x012C
    assert step.zero == 0
    assert step.error == 0

    # 3. Suma máxima 8-bit: din1(255) + din2(255) = 510 (0x01FE)
    step = model.execute_raw(0x08, 255, 255, 0)
    assert step.dout == 0x01FE
    assert step.zero == 0
    assert step.error == 0

    # 4. Suma cero: 0 + 0 = 0 (zero=1)
    step = model.execute_raw(0x08, 0, 0, 0)
    assert step.dout == 0x0000
    assert step.zero == 1
    assert step.error == 0


def test_sub_opcode_underflow_and_wraparound():
    """Verifica restas con resultado positivo, cero y underflow de 16 bits sin error."""
    model = AsicReferenceModel()

    # cmd: muxA=din1 (00), muxB=din2 (01), op=SUB (001) -> 0b00001001 = 0x09
    # 1. Positivo: 20 - 5 = 15
    step = model.execute_raw(0x09, 20, 5, 0)
    assert step.dout == 0x000F
    assert step.zero == 0
    assert step.error == 0

    # 2. Igual: 100 - 100 = 0
    step = model.execute_raw(0x09, 100, 100, 0)
    assert step.dout == 0x0000
    assert step.zero == 1
    assert step.error == 0

    # 3. Underflow: 5 - 20 = -15 -> 0xFFF1 (16 bits)
    step = model.execute_raw(0x09, 5, 20, 0)
    assert step.dout == 0xFFF1
    assert step.zero == 0
    assert step.error == 0

    # 4. Underflow extremo: 0 - 1 = -1 -> 0xFFFF (16 bits)
    step = model.execute_raw(0x09, 0, 1, 0)
    assert step.dout == 0xFFFF
    assert step.zero == 0
    assert step.error == 0


def test_mul_opcode_boundary_cases():
    """Verifica multiplicación estándar, máxima y por cero."""
    model = AsicReferenceModel()

    # cmd: muxA=din1 (00), muxB=din2 (01), op=MUL (010) -> 0b00001010 = 0x0A
    # 1. 12 * 12 = 144 (0x0090)
    step = model.execute_raw(0x0A, 12, 12, 0)
    assert step.dout == 0x0090
    assert step.zero == 0
    assert step.error == 0

    # 2. 255 * 255 = 65025 (0xFE01)
    step = model.execute_raw(0x0A, 255, 255, 0)
    assert step.dout == 0xFE01
    assert step.zero == 0
    assert step.error == 0

    # 3. 0 * 123 = 0 (zero=1)
    step = model.execute_raw(0x0A, 0, 123, 0)
    assert step.dout == 0x0000
    assert step.zero == 1
    assert step.error == 0


def test_div_opcode_and_division_by_zero():
    """Verifica división entera y caso especial de división por cero (0xFFFF, error=1)."""
    model = AsicReferenceModel()

    # cmd: muxA=din1 (00), muxB=din2 (01), op=DIV (011) -> 0b00001011 = 0x0B
    # 1. División entera: 100 / 7 = 14 (0x000E)
    step = model.execute_raw(0x0B, 100, 7, 0)
    assert step.dout == 0x000E
    assert step.zero == 0
    assert step.error == 0

    # 2. Fraccionario menor a 1: 5 / 10 = 0 (zero=1)
    step = model.execute_raw(0x0B, 5, 10, 0)
    assert step.dout == 0x0000
    assert step.zero == 1
    assert step.error == 0

    # 3. DIVISIÓN POR CERO: 100 / 0 -> dout=0xFFFF, error=1, zero=0
    step = model.execute_raw(0x0B, 100, 0, 0)
    assert step.dout == 0xFFFF
    assert step.error == 1
    assert step.zero == 0


def test_error_flag_is_not_inherited_after_division_by_zero():
    """
    CRITERIO EXPLÍCITO:
    Una operación de feedback justo después de una división por cero
    produce error=0 (el error nunca se hereda entre ciclos).
    """
    model = AsicReferenceModel()
    model.reset()

    # Paso 1: Provocar división por cero (Vector 26: 100 / 0)
    # cmd 0x0B: din1 / din2
    step1 = model.execute_raw(0x0B, 100, 0, 0)
    assert step1.dout == 0xFFFF
    assert step1.error == 1
    assert step1.zero == 0
    # Feedback almacena el byte bajo: 0xFFFF & 0xFF = 0xFF
    assert model.feedback == 0xFF

    # Paso 2: Operación usando feedback (Vector 27: ADD FB + 0)
    # cmd: muxA=FB (11), muxB=din1 (00), op=ADD (000) -> 0b11000000 = 0x60
    step2 = model.execute_raw(0x60, 0, 0, 0)

    # Resultado esperado: 0xFF + 0 = 0x00FF, zero=0, ERROR=0
    assert step2.dout == 0x00FF
    assert step2.error == 0, "FALLA CRÍTICA: El error fue heredado indebidamente!"
    assert step2.zero == 0
    assert step2.feedback_in == 0xFF


def test_load_erratum_behavior():
    """Verifica que el opcode LOAD reproduzca el erratum conocido devolviendo 0x0000."""
    model = AsicReferenceModel()
    # cmd: muxA=din1 (00), muxB=din2 (01), op=LOAD (101) -> 0b00001101 = 0x0D
    step = model.execute_raw(0x0D, 0, 3, 0)
    assert step.dout == 0x0000
    assert step.zero == 1
    assert step.error == 0


def test_store_opcode():
    """Verifica que STORE escriba en la memoria interna y saque el valor en dout."""
    model = AsicReferenceModel()
    # cmd: muxA=din1 (00), muxB=din2 (01), op=STORE (110) -> 0b00001110 = 0x0E
    # din1=171 (0xAB), din2=3 (dirección)
    step = model.execute_raw(0x0E, 171, 3, 0)
    assert step.dout == 0x00AB
    assert step.zero == 0
    assert step.error == 0
    assert model.memory[3] == 0xAB


def test_feedback_sequences_continuity():
    """
    Verifica que las secuencias continuas se ejecuten sin reset
    y propaguen correctamente el acumulado de feedback.
    """
    model = AsicReferenceModel()

    # --- Secuencia 23-25: Feedback básico ---
    model.reset()
    # 23: ADD 5 + 10 = 15
    res23 = model.execute_raw(0x08, 5, 10, 0)
    assert res23.dout == 15

    # 24: ADD din3(20) + FB(15) = 35 (0x0023)
    # cmd 0x58 -> muxA=din3 (10), muxB=FB (11), op=ADD (000) -> 0b10110000 = 0x58 (o 0b1011000)
    res24 = model.execute_raw(0x58, 0, 0, 20)
    assert res24.dout == 35

    # 25: MUL FB(35) * din1(2) = 70 (0x0046)
    # cmd 0x62 -> muxA=FB (11), muxB=din1 (00), op=MUL (010) -> 0b11000010 = 0x62
    res25 = model.execute_raw(0x62, 2, 0, 0)
    assert res25.dout == 70

    # --- Secuencia 28-30: Acumulador ---
    model.reset()
    # 28: 5 + 10 = 15
    res28 = model.execute_raw(0x08, 5, 10, 0)
    assert res28.dout == 15

    # 29: ADD FB(15) + din3(15) = 30 (0x001E)
    # cmd 0x70 -> muxA=FB (11), muxB=din3 (10), op=ADD (000) -> 0b11100000 = 0x70 (o 0b1110000)
    # Note: 0x70 = 0b01110000 -> muxA=11 (FB), muxB=10 (din3), op=000 (ADD)
    res29 = model.execute_raw(0x70, 0, 0, 15)
    assert res29.dout == 30

    # 30: ADD FB(30) + din1(20) = 50 (0x0032)
    # cmd 0x60 -> muxA=FB (11), muxB=din1 (00), op=ADD (000) -> 0b11000000 = 0x60
    res30 = model.execute_raw(0x60, 20, 0, 0)
    assert res30.dout == 50

    # --- Secuencia 31-36: Polinomio de Horner ---
    model.reset()
    # 31: MUL din1(2) * din2(1) = 2
    res31 = model.execute_raw(0x0A, 2, 1, 0)
    assert res31.dout == 2

    # 32: ADD FB(2) + din2(2) = 4
    # cmd 0x68 -> muxA=FB (11), muxB=din2 (01), op=ADD (000) -> 0b1101000 = 0x68
    res32 = model.execute_raw(0x68, 0, 2, 0)
    assert res32.dout == 4

    # 33: MUL FB(4) * din1(2) = 8
    res33 = model.execute_raw(0x62, 2, 0, 0)
    assert res33.dout == 8

    # 34: ADD FB(8) + din2(3) = 11 (0x000B)
    res34 = model.execute_raw(0x68, 0, 3, 0)
    assert res34.dout == 11

    # 35: MUL FB(11) * din1(2) = 22 (0x0016)
    res35 = model.execute_raw(0x62, 2, 0, 0)
    assert res35.dout == 22

    # 36: ADD FB(22) + din2(4) = 26 (0x001A)
    res36 = model.execute_raw(0x68, 0, 4, 0)
    assert res36.dout == 26
