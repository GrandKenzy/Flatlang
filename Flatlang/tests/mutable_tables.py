"""Drive the same mutations through text tables and validated LMEM packages."""

from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


TABLES = """@DTABLE T
| key | bits | tag | wide |
| A | 00000 | 0xA1 | 0x0000 |
| B | 00000 | 0xB2 | 0x0000 |
@END
@TABLE Fixed
| key | bits |
| C | 00000 |
@END
"""


class MutableTables(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name, text in {
            "linker": "DATA data\nCORE core\nORCH orch\nCODE code",
            "core": "DEFINE Three 11\nEMISOR BYTE 00000000",
            "data": "D 00000 = b\"00101\"",
        }.items():
            (self.root / name).write_text(text, encoding="utf-8")

    def invoke(self, *args, ok=True):
        process = subprocess.run([EXE, *args], cwd=self.root, capture_output=True,
                                 encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(process.returncode, 0 if ok else 1, process.stderr + process.stdout)
        return process

    def pack(self, tables=TABLES):
        (self.root / "tables").write_text(tables, encoding="utf-8")
        self.invoke("--build-mem", "tables", "-o", "memory.fmem")
        return (self.root / "memory.fmem").read_bytes()

    def compile(self, orch, code, expected):
        (self.root / "orch").write_text(orch, encoding="utf-8")
        (self.root / "code").write_text(code, encoding="utf-8")
        output = self.root / "output.bin"
        output.write_bytes(b"preserve on error")
        process = self.invoke("linker", "-o", output.name, ok=expected is not None)
        self.assertEqual(output.read_bytes(), expected if expected is not None else b"preserve on error")
        return process

    def both(self, rules, code, expected, tables=TABLES):
        package = self.pack(tables)
        for source in (tables, 'LMEM "memory.fmem"\n'):
            with self.subTest(source=source):
                self.compile(source + rules, code, expected)
        self.assertEqual((self.root / "memory.fmem").read_bytes(), package)

    def test_width_aliasing_and_readback(self):
        self.both("""RULE Write:
IFSLOT $T.key
SET ?bits Three
SET ?wide ?bits
SET ?bits D
SET ?bits ?bits
PUT ?wide LE
PUT ?bits
ENDIFSLOT
RULE Read:
IFSLOT $T.key
PUT ?bits
ELIFSLOT $Fixed.key
PUT ?bits
ENDIFSLOT
""", "Write A\nRead A\nRead B\nRead C", b"\x03\x00\x29\x40\x00")
        self.compile('LMEM "memory.fmem"\nRULE Read:\nIFSLOT $T.key\nPUT ?wide\nENDIFSLOT',
                     "Read A", b"\0\0")

    def test_reindex_first_match_and_old_keys(self):
        self.both("""RULE Find:
IFSLOT $T.bits
PUT ?tag
ELSESLOT
BYTE 0xFF
ENDIFSLOT
RULE Move:
IFSLOT $T.key
SET ?bits 1
ENDIFSLOT
RULE Reset:
IFSLOT $T.key
SET ?bits 0
ENDIFSLOT
""", "Find 00000\nMove A\nFind 00000\nFind 00001\nMove B\nFind 00000\n"
     "Find 00001\nReset A\nFind 00001\nFind 00000", bytes.fromhex("A1 B2 A1 FF A1 B2 A1"))

    def test_jumpif_does_not_consume_and_hex_lookup_is_consistent(self):
        self.both("""RULE Change:
JUMPIF $T.key
SET ?tag 0xF
JUMPEND
IFSLOT $T.key
PUT ?tag
ENDIFSLOT
RULE Check:
IFSLOT $T.tag
PUT ?tag
ENDIFSLOT
""", "Change B\nCheck 0x0F", b"\x0f\x0f")

    def test_replace_observes_change(self):
        self.both("RULE Write:\nIFSLOT $T.key\nBYTE 0x00\nSET ?bits 11\n"
                  "REPLACE 00000 0 ?bits\nENDIFSLOT", "Write A", b"\x18")

    def test_no_mutation_in_untaken_branch(self):
        self.both("RULE Select:\nIFSLOT $Fixed.key\nELIFSLOT $T.key\nSET ?bits 1\n"
                  "ENDIFSLOT\nRULE Read:\nIFSLOT $T.key\nPUT ?bits\nENDIFSLOT",
                  "Select C\nRead A", b"\0")

    def test_invalid_writes(self):
        for statement in ("SET ?bits 000000", "SET ?bits ?tag", "SET ?key 1",
                          "SET ?bits ?key", "SET ?absent 0", "SET ?bits", "SET bits 1",
                          "SET ?bits 1 0", "SET ?bits 12"):
            with self.subTest(statement=statement):
                self.both("RULE W:\nIFSLOT $T.key\n" + statement + "\nENDIFSLOT", "W A", None)
        for rules in ("SET ?bits 1", "IFSLOT IMM 00000000\nSET ?value 1\nENDIFSLOT",
                      "IFSLOT $Fixed.key\nSET ?bits 1\nENDIFSLOT"):
            self.both("RULE W:\n" + rules, "W C", None)

    def test_v1_read_only_and_mixed_permissions(self):
        fixed = "@TABLE Fixed\n| key | bits |\n| C | 00000 |\n@END\n"
        for tables, version in ((fixed, 1), (TABLES, 2)):
            package = self.pack(tables)
            self.assertEqual(struct.unpack_from("<Q", package, 8)[0], version)
            self.compile('LMEM "memory.fmem"\nRULE W:\nIFSLOT $Fixed.key\nSET ?bits 1\nENDIFSLOT',
                         "W C", None)

    def test_invalid_v2_records(self):
        original = self.pack()
        directory = struct.unpack_from("<Q", original, 48)[0]
        for offset, value in ((8, 3), (8, 2**32 + 2), (directory + 48, 2),
                              (directory + 48, 0), (directory + 56 + 48, 4),
                              (directory + 32, directory + 48), (directory + 16, 2**64 - 1)):
            with self.subTest(offset=offset, value=value):
                changed = bytearray(original)
                struct.pack_into("<Q", changed, offset, value)
                (self.root / "memory.fmem").write_bytes(changed)
                self.compile('LMEM "memory.fmem"', "", None)

    def test_wider_than_native_integers(self):
        self.both("RULE W:\nIFSLOT $T.key\nSET ?bits 0xFA\nPUT ?bits\nENDIFSLOT",
                  "W A", bytes(16) + b"\x7d\x00",
                  "@DTABLE T\n| key | bits |\n| A | " + "0" * 137 + " |\n@END\n")

    def test_v1_emitter_named_set_still_works(self):
        (self.root / "core").write_text("EMISOR SET 00000000", encoding="utf-8")
        self.compile("RULE Emit:\nSET 0x4D", "Emit", b"M")

    def test_repeated_writes_reuse_index_after_growth(self):
        rows = "".join(f"| k{i} | 0x0000 | 0x{i:02X} |\n" for i in range(64))
        tables = "@DTABLE Many\n| key | id | value |\n" + rows + "@END\n"
        rules = """RULE Update:
IFSLOT $Many.key
SET ?id ?value
ENDIFSLOT
RULE Lookup:
IFSLOT $Many.id
PUT ?value
ENDIFSLOT
"""
        code = "".join(f"Update k{i}\nLookup 0x{i:04X}\n" for i in range(64))
        self.both(rules, code, bytes(range(64)), tables)


if __name__ == "__main__":
    EXE = Path(sys.argv.pop()).resolve()
    unittest.main(verbosity=2)
