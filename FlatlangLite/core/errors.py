"""Errores del núcleo y mensajes explícitos de FERROR."""


class FlatLangError(ValueError):
    pass


class ForcedError(FlatLangError):
    def __init__(self, message: str, orch_line: int) -> None:
        super().__init__(message)
        self.message = message
        self.orch_line = orch_line
        self.code_line = 0

    def __str__(self) -> str:
        location = f"ORCH, línea {self.orch_line}: FERROR: {self.message}"
        if self.code_line:
            return f"CODE.flang, línea {self.code_line}: {location}"
        return location
