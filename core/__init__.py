"""Núcleo del prototipo de FlatLang."""

from .compiler import Compilation, LINK_ORDER, compile_sources
from .errors import FlatLangError
from .rules import Point, PointCatalog, Rule, RuleCatalog
from .tables import Table, TableCatalog

__all__ = (
    "Compilation",
    "FlatLangError",
    "LINK_ORDER",
    "Point",
    "PointCatalog",
    "Rule",
    "RuleCatalog",
    "Table",
    "TableCatalog",
    "compile_sources",
)
