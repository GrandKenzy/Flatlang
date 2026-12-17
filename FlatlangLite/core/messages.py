"""Lectura de mensajes literales de diagnóstico, independientes de DATA."""

from .errors import FlatLangError


def parse_error_message(line: str) -> str:
    token = line[len("FERROR"):].strip()
    if not token.startswith('"'):
        raise FlatLangError('se esperaba FERROR "mensaje"')
    chars: list[str] = []
    index = 1
    while index < len(token):
        char = token[index]
        if char == '"':
            if index != len(token) - 1:
                raise FlatLangError("texto después del mensaje de FERROR")
            return "".join(chars)
        if char == "\\":
            index += 1
            if index >= len(token):
                raise FlatLangError("escape de FERROR sin cierre")
            char = token[index]
            if char == "n":
                char = "\n"
            elif char == "r":
                char = "\r"
            elif char == "t":
                char = "\t"
            elif char not in ('"', "\\"):
                raise FlatLangError("escape de FERROR no admitido")
        if char == "\x00":
            raise FlatLangError("el mensaje de FERROR no admite NUL")
        chars.append(char)
        index += 1
    raise FlatLangError("mensaje de FERROR sin cierre")
