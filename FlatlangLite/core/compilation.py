"""Resultado de compilación y ensamblado de los buffers finales."""

from dataclasses import dataclass

from .bits import BitBuffer
from .data import DataTable
from .rules import PointCatalog, RuleCatalog
from .tables import TableCatalog


@dataclass(slots=True)
class Compilation:
    code: BitBuffer
    data: DataTable
    pushed: BitBuffer
    tables: TableCatalog
    rules: RuleCatalog
    points: PointCatalog

    def binary(self) -> BitBuffer:
        output = BitBuffer()
        output.append_pattern(self.pushed)
        output.append_pattern(self.code)
        return output
