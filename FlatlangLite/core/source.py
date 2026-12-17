"""Utilidades compartidas al leer los cuatro archivos fuente."""

from dataclasses import dataclass
from typing import Iterable, Iterator


@dataclass(slots=True)
class SourceLine:
    line_number: int
    text: str


def content_lines(lines: Iterable[str]) -> Iterator[SourceLine]:
    for line_number, original in enumerate(lines, 1):
        line = strip_comment(original)
        if line:
            yield SourceLine(line_number, line)


def strip_comment(line: str) -> str:
    quoted = False
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif char == ";" and not quoted:
            return line[:index].strip()
    return line.strip()
