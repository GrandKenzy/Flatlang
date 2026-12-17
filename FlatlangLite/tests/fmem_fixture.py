"""Small independent FMEM fixture with duplicate keys and exact bit widths."""

TABLES_A = """@TABLE Registers
| name | bits | patch |
| RAX | 0x1234 | 101 |
| RAX | 0xFFFF | 000 |
| RBX | 0x00a5 | 010 |
@END
@TABLE Small
| key | bits |
| 0x01 | 1 |
| 00000001 | 0 |
| word | NLL |
@END
"""

TABLES_B = """@TABLE Extra
| name | bits |
| X | 11111 |
@END
@TABLE Empty
| name | bits |
@END
"""

CORE = "EMISOR WORD 0x0000\n"
RULES = """RULE Emit:
IFSLOT $Registers.name
WORD 0x0000
REPLACE 000 0 ?patch
PUT ?bits LE
PUT ?bits BE
ELSESLOT
WORD 0xFFFF
ENDIFSLOT
RULE Raw:
IFSLOT $Small.key
PUT ?bits
ENDIFSLOT
RULE ExtraEmit:
IFSLOT $Extra.name
PUT ?bits
ENDIFSLOT
"""
CODE = "Emit RAX\nEmit RBX\nEmit Missing\nRaw 0x01\nRaw 00000001\nExtraEmit X\n"
EXPECTED = bytes.fromhex("a000341212344000a50000a5ffffbe")
EXPECTED_BITS = 119


def write_project(folder, orch):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "sub").mkdir(exist_ok=True)
    (folder / "data.flang").write_text("", encoding="utf-8")
    (folder / "core.flang").write_text(CORE, encoding="utf-8")
    (folder / "code.flang").write_text(CODE, encoding="utf-8")
    (folder / "sub/orquestador.flang").write_text(orch, encoding="utf-8")
    linker = folder / "linker"
    linker.write_text("DATA data.flang\nCORE core.flang\nORCH sub/orquestador.flang\nCODE code.flang\n",
                      encoding="utf-8")
    return linker
