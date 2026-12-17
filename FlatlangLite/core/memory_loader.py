"""LMEM path syntax and package registration, independent of rule execution."""

from pathlib import Path

from .errors import FlatLangError
from .fmem_reader import decode_memory


def memory_path(token):
    token = token.strip()
    if not token.startswith('"'):
        raise FlatLangError('se esperaba LMEM "ruta"')
    chars = []
    index = 1
    while index < len(token):
        char = token[index]
        if char == '"':
            if index + 1 != len(token) or not chars:
                raise FlatLangError("ruta LMEM vacía o con texto adicional")
            return "".join(chars)
        if char == "\\":
            index += 1
            if index >= len(token) or token[index] not in ('"', "\\"):
                raise FlatLangError("escape de ruta LMEM inválido")
            char = token[index]
        if char == "\0":
            raise FlatLangError("ruta LMEM con NUL")
        chars.append(char)
        index += 1
    raise FlatLangError("ruta LMEM sin cierre")


def load_memory(token, catalog, line, base_dir, dependencies):
    path = (Path(base_dir) / memory_path(token)).resolve()
    try:
        tables = decode_memory(path.read_bytes())
    except (OSError, FlatLangError) as exc:
        raise FlatLangError(f"línea {line}, LMEM {path}: {exc}") from exc
    for table in tables:
        catalog.add(table, line)
    if dependencies is not None and path not in dependencies:
        dependencies.append(path)
