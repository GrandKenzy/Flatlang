"""Núcleo del prototipo de FlatLang."""

from .compiler import Compilation, LINK_ORDER, compile_sources
from .errors import FlatLangError, ForcedError
from .rules import Point, PointCatalog, Rule, RuleCatalog
from .tables import Table, TableCatalog
from .fmem_writer import build_memory

__all__ = (
    "Compilation",
    "FlatLangError",
    "ForcedError",
    "LINK_ORDER",
    "Point",
    "PointCatalog",
    "Rule",
    "RuleCatalog",
    "Table",
    "TableCatalog",
    "compile_sources",
    "build_memory",
)
