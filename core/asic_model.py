"""
Modelo de Referencia de la CPU/ALU de 16 bits del ASIC.

Implementa la máquina de estados, el banco de memoria de 16 posiciones,
el registro de feedback de 8 bits y las reglas de ejecución de los 7 opcodes.
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional
from core.vectors import TestVector, Opcode, OperandSource


@dataclass
class StepResult:
    dout: int
    zero: int
    error: int
    operand_a: int
    operand_b: int
    feedback_in: int
    feedback_out: int
    opcode: Opcode
    opcode_name: str


@dataclass
class VectorExecutionResult:
    vector: TestVector
    actual_dout: int
    actual_zero: int
    actual_error: int
    passed: bool
    is_erratum: bool
    operand_a: int
    operand_b: int
    feedback_in: int
    feedback_out: int
    status_text: str


class AsicReferenceModel:
    """
    Modelo de referencia del procesador de 16 bits.
    Mantiene el estado interno de feedback (8 bits) y banco de memoria (16 bytes).
    """

    def __init__(self) -> None:
        self.feedback: int = 0
        self.memory: List[int] = [0] * 16
        self.last_error: int = 0

    def reset(self) -> None:
        """Reinicia el estado interno a los valores iniciales de arranque."""
        self.feedback = 0
        self.memory = [0] * 16
        self.last_error = 0

    def _resolve_operand(self, selector: OperandSource, din1: int, din2: int, din3: int) -> int:
        """Resuelve el operando (8 bits) según el selector mux."""
        if selector == OperandSource.DIN1:
            return din1 & 0xFF
        elif selector == OperandSource.DIN2:
            return din2 & 0xFF
        elif selector == OperandSource.DIN3:
            return din3 & 0xFF
        elif selector == OperandSource.FEEDBACK:
            return self.feedback & 0xFF
        return 0

    def execute_raw(self, cmd: int, din1: int, din2: int, din3: int) -> StepResult:
        """
        Ejecuta un ciclo de instrucción sobre el modelo de referencia.

        cmd[6:5] -> muxA
        cmd[4:3] -> muxB
        cmd[2:0] -> opcode
        """
        mux_a_sel = OperandSource((cmd >> 5) & 0x03)
        mux_b_sel = OperandSource((cmd >> 3) & 0x03)
        opcode_raw = cmd & 0x07
        opcode = Opcode(opcode_raw)

        fb_in = self.feedback & 0xFF
        op_a = self._resolve_operand(mux_a_sel, din1, din2, din3)
        op_b = self._resolve_operand(mux_b_sel, din1, din2, din3)

        dout = 0
        error = 0

        if opcode == Opcode.ADD:
            dout = (op_a + op_b) & 0xFFFF
        elif opcode == Opcode.SUB:
            # 16-bit wraparound sin error
            dout = (op_a - op_b) & 0xFFFF
        elif opcode == Opcode.MUL:
            dout = (op_a * op_b) & 0xFFFF
        elif opcode == Opcode.DIV:
            if op_b == 0:
                dout = 0xFFFF
                error = 1
            else:
                dout = (op_a // op_b) & 0xFFFF
                error = 0
        elif opcode == Opcode.NOP4 or opcode == Opcode.NOP7:
            dout = 0x0000
            error = 0
        elif opcode == Opcode.LOAD:
            # Erratum conocido en hardware: siempre devuelve 0
            dout = 0x0000
            error = 0
        elif opcode == Opcode.STORE:
            addr = op_b & 0x0F
            self.memory[addr] = op_a & 0xFF
            dout = op_a & 0xFFFF
            error = 0

        # Bandera Zero: activa únicamente cuando dout es 0x0000
        zero = 1 if (dout == 0x0000) else 0

        # Actualizar feedback para la siguiente operación (byte bajo de dout)
        fb_out = dout & 0xFF
        self.feedback = fb_out
        self.last_error = error

        return StepResult(
            dout=dout,
            zero=zero,
            error=error,
            operand_a=op_a,
            operand_b=op_b,
            feedback_in=fb_in,
            feedback_out=fb_out,
            opcode=opcode,
            opcode_name=opcode.label,
        )

    def execute_vector(self, vector: TestVector, auto_manage_reset: bool = True) -> VectorExecutionResult:
        """
        Ejecuta un TestVector individual, gestionando el reset de secuencias continuas.
        """
        if auto_manage_reset and not vector.preserve_feedback_before:
            self.reset()

        step = self.execute_raw(vector.cmd, vector.din1, vector.din2, vector.din3)

        passed = (
            step.dout == vector.expected_dout
            and step.zero == vector.expected_zero
            and step.error == vector.expected_error
        )

        status_text = "PASS" if passed else "FAIL"
        if vector.is_erratum and passed:
            status_text = "ERRATUM (PASS)"

        return VectorExecutionResult(
            vector=vector,
            actual_dout=step.dout,
            actual_zero=step.zero,
            actual_error=step.error,
            passed=passed,
            is_erratum=vector.is_erratum,
            operand_a=step.operand_a,
            operand_b=step.operand_b,
            feedback_in=step.feedback_in,
            feedback_out=step.feedback_out,
            status_text=status_text,
        )

    def run_campaign(self, vectors: List[TestVector]) -> List[VectorExecutionResult]:
        """
        Ejecuta una campaña completa de vectores respetando las dependencias de secuencia.
        """
        self.reset()
        results: List[VectorExecutionResult] = []

        for vector in vectors:
            # Si el vector no preserva el feedback del paso anterior (es inicio de grupo o prueba aislada), reset
            if not vector.preserve_feedback_before:
                self.reset()

            res = self.execute_vector(vector, auto_manage_reset=False)
            results.append(res)

        return results
