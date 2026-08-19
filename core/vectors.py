"""
Módulo de Vectores de Prueba para el Microprocesador/ASIC de 16 bits.

Define las estructuras de datos y el catálogo oficial de 37 vectores
descritos en el Apéndice B de la Guía de Pruebas CMSIS-RTOS2.
"""

from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import List, Optional
import zipfile
import xml.etree.ElementTree as ET


class Opcode(IntEnum):
    ADD = 0
    SUB = 1
    MUL = 2
    DIV = 3
    NOP4 = 4
    LOAD = 5
    STORE = 6
    NOP7 = 7

    @property
    def label(self) -> str:
        names = {
            Opcode.ADD: "ADD",
            Opcode.SUB: "SUB",
            Opcode.MUL: "MUL",
            Opcode.DIV: "DIV",
            Opcode.NOP4: "NOP",
            Opcode.LOAD: "LOAD",
            Opcode.STORE: "STORE",
            Opcode.NOP7: "NOP",
        }
        return names.get(self, "UNKNOWN")


class OperandSource(IntEnum):
    DIN1 = 0
    DIN2 = 1
    DIN3 = 2
    FEEDBACK = 3

    @property
    def label(self) -> str:
        names = {
            OperandSource.DIN1: "din1",
            OperandSource.DIN2: "din2",
            OperandSource.DIN3: "din3",
            OperandSource.FEEDBACK: "feedback",
        }
        return names.get(self, "unknown")


@dataclass
class TestVector:
    id: int
    name: str
    cmd: int
    din1: int
    din2: int
    din3: int
    expected_dout: int
    expected_zero: int
    expected_error: int
    tb_status: str = "PASS"
    is_erratum: bool = False
    sequence_group: Optional[str] = None
    preserve_feedback_before: bool = False

    @property
    def opcode(self) -> Opcode:
        return Opcode(self.cmd & 0x07)

    @property
    def mux_a(self) -> OperandSource:
        return OperandSource((self.cmd >> 5) & 0x03)

    @property
    def mux_b(self) -> OperandSource:
        return OperandSource((self.cmd >> 3) & 0x03)

    @property
    def cmd_hex(self) -> str:
        return f"0x{self.cmd:02X}"

    @property
    def expected_dout_hex(self) -> str:
        return f"0x{self.expected_dout:04X}"


# 37 Vectores Oficiales extraídos de Guia_Pruebas_Microprocesador_16bit_CMSIS_RTOS2.docx (Tabla 39)
OFFICIAL_37_VECTORS: List[TestVector] = [
    TestVector(0, "ADD basic 10+20", 0x08, 10, 20, 0, 0x001E, 0, 0),
    TestVector(1, "ADD carry 200+100", 0x08, 200, 100, 0, 0x012C, 0, 0),
    TestVector(2, "ADD max 255+255", 0x08, 255, 255, 0, 0x01FE, 0, 0),
    TestVector(3, "ADD zero 0+0", 0x08, 0, 0, 0, 0x0000, 1, 0),
    TestVector(4, "SUB basic 20-5", 0x09, 20, 5, 0, 0x000F, 0, 0),
    TestVector(5, "SUB equal 100-100", 0x09, 100, 100, 0, 0x0000, 1, 0),
    TestVector(6, "SUB underflow 5-20", 0x09, 5, 20, 0, 0xFFF1, 0, 0),
    TestVector(7, "SUB underflow 0-1", 0x09, 0, 1, 0, 0xFFFF, 0, 0),
    TestVector(8, "MUL small 12x12", 0x0A, 12, 12, 0, 0x0090, 0, 0),
    TestVector(9, "MUL large 200x200", 0x0A, 200, 200, 0, 0x9C40, 0, 0),
    TestVector(10, "MUL max 255x255", 0x0A, 255, 255, 0, 0xFE01, 0, 0),
    TestVector(11, "MUL zero 0x123", 0x0A, 0, 123, 0, 0x0000, 1, 0),
    TestVector(12, "DIV basic 100/7", 0x0B, 100, 7, 0, 0x000E, 0, 0),
    TestVector(13, "DIV exact 144/12", 0x0B, 144, 12, 0, 0x000C, 0, 0),
    TestVector(14, "DIV frac 5/10", 0x0B, 5, 10, 0, 0x0000, 1, 0),
    TestVector(15, "DIV by zero 100/0", 0x0B, 100, 0, 0, 0xFFFF, 0, 1),
    TestVector(16, "DIV 0/5", 0x0B, 0, 5, 0, 0x0000, 1, 0),
    TestVector(17, "NOP op100", 0x0C, 55, 77, 0, 0x0000, 1, 0),
    TestVector(18, "NOP op111", 0x0F, 55, 77, 0, 0x0000, 1, 0),
    TestVector(19, "STORE A=AB addr=3", 0x0E, 171, 3, 0, 0x00AB, 0, 0),
    TestVector(20, "LOAD addr=3 erratum", 0x0D, 0, 3, 0, 0x0000, 1, 0, is_erratum=True),
    TestVector(21, "ADD din1 + din3", 0x10, 10, 0, 30, 0x0028, 0, 0),
    TestVector(22, "MUL din2 * din3", 0x32, 0, 5, 7, 0x0023, 0, 0),
    # Secuencia 23-25: Feedback básico
    TestVector(23, "ADD din1+din2=15", 0x08, 5, 10, 0, 0x000F, 0, 0, sequence_group="SEQ_23_25", preserve_feedback_before=False),
    TestVector(24, "ADD din3+FB=35", 0x58, 0, 0, 20, 0x0023, 0, 0, sequence_group="SEQ_23_25", preserve_feedback_before=True),
    TestVector(25, "MUL FB*din1=70", 0x62, 2, 0, 0, 0x0046, 0, 0, sequence_group="SEQ_23_25", preserve_feedback_before=True),
    # Secuencia 26-27: DIV/0 seguido de feedback (no herencia de error)
    TestVector(26, "DIV by zero", 0x0B, 100, 0, 0, 0xFFFF, 0, 1, sequence_group="SEQ_26_27", preserve_feedback_before=False),
    TestVector(27, "ADD FB+0 after err", 0x60, 0, 0, 0, 0x00FF, 0, 0, sequence_group="SEQ_26_27", preserve_feedback_before=True),
    # Secuencia 28-30: Acumulador
    TestVector(28, "ACC step1 5+10", 0x08, 5, 10, 0, 0x000F, 0, 0, sequence_group="SEQ_28_30", preserve_feedback_before=False),
    TestVector(29, "ACC step2 +15", 0x70, 0, 0, 15, 0x001E, 0, 0, sequence_group="SEQ_28_30", preserve_feedback_before=True),
    TestVector(30, "ACC step3 +20", 0x60, 20, 0, 0, 0x0032, 0, 0, sequence_group="SEQ_28_30", preserve_feedback_before=True),
    # Secuencia 31-36: Polinomio de Horner
    TestVector(31, "HORNER step1 x*a", 0x0A, 2, 1, 0, 0x0002, 0, 0, sequence_group="SEQ_31_36", preserve_feedback_before=False),
    TestVector(32, "HORNER step2 +b", 0x68, 0, 2, 0, 0x0004, 0, 0, sequence_group="SEQ_31_36", preserve_feedback_before=True),
    TestVector(33, "HORNER step3 *x", 0x62, 2, 0, 0, 0x0008, 0, 0, sequence_group="SEQ_31_36", preserve_feedback_before=True),
    TestVector(34, "HORNER step4 +c", 0x68, 0, 3, 0, 0x000B, 0, 0, sequence_group="SEQ_31_36", preserve_feedback_before=True),
    TestVector(35, "HORNER step5 *x", 0x62, 2, 0, 0, 0x0016, 0, 0, sequence_group="SEQ_31_36", preserve_feedback_before=True),
    TestVector(36, "HORNER step6 +d", 0x68, 0, 4, 0, 0x001A, 0, 0, sequence_group="SEQ_31_36", preserve_feedback_before=True),
]


def get_default_vectors() -> List[TestVector]:
    """Retorna una copia independiente del catálogo de 37 vectores de prueba."""
    import copy
    return copy.deepcopy(OFFICIAL_37_VECTORS)


def extract_vectors_from_docx(docx_path: str | Path) -> List[TestVector]:
    """
    Extrae los vectores determinísticos desde el archivo .docx de la guía oficial.
    Si ocurre algún error o el archivo no existe, retorna los vectores predeterminados.
    """
    path = Path(docx_path)
    if not path.exists():
        return get_default_vectors()

    try:
        with zipfile.ZipFile(path) as z:
            tree = ET.fromstring(z.read("word/document.xml"))

        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        tables = tree.findall(".//w:tbl", ns)

        vector_table = None
        for tbl in tables:
            rows = tbl.findall(".//w:tr", ns)
            if not rows:
                continue
            headers = [" ".join(c.itertext()).strip() for c in rows[0].findall(".//w:tc", ns)]
            if len(headers) >= 10 and "ID" in headers[0] and "CMD" in headers[2]:
                vector_table = tbl
                break

        if vector_table is None:
            return get_default_vectors()

        vectors: List[TestVector] = []
        rows = vector_table.findall(".//w:tr", ns)
        for r in rows[1:]:
            cols = [" ".join(c.itertext()).strip() for c in r.findall(".//w:tc", ns)]
            if len(cols) < 10:
                continue

            v_id = int(cols[0])
            name = cols[1]
            cmd = int(cols[2], 16) if cols[2].startswith("0x") else int(cols[2])
            din1 = int(cols[3])
            din2 = int(cols[4])
            din3 = int(cols[5])
            exp_dout = int(cols[6], 16) if cols[6].startswith("0x") else int(cols[6])
            exp_z = int(cols[7])
            exp_e = int(cols[8])
            tb_status = cols[9]

            seq_group = None
            preserve_fb = False
            if 23 <= v_id <= 25:
                seq_group = "SEQ_23_25"
                preserve_fb = (v_id > 23)
            elif 26 <= v_id <= 27:
                seq_group = "SEQ_26_27"
                preserve_fb = (v_id > 26)
            elif 28 <= v_id <= 30:
                seq_group = "SEQ_28_30"
                preserve_fb = (v_id > 28)
            elif 31 <= v_id <= 36:
                seq_group = "SEQ_31_36"
                preserve_fb = (v_id > 31)

            vectors.append(
                TestVector(
                    id=v_id,
                    name=name,
                    cmd=cmd,
                    din1=din1,
                    din2=din2,
                    din3=din3,
                    expected_dout=exp_dout,
                    expected_zero=exp_z,
                    expected_error=exp_e,
                    tb_status=tb_status,
                    is_erratum=(v_id == 20),
                    sequence_group=seq_group,
                    preserve_feedback_before=preserve_fb,
                )
            )
        return vectors if len(vectors) == 37 else get_default_vectors()

    except Exception:
        return get_default_vectors()
