"""Referencias de bits y números independientes de la representación del núcleo."""

import random
import unittest

from core.bits import BitBuffer
from core.byteorder import ORDER_BE, ORDER_LE, append_ordered
from core.errors import FlatLangError
from core.numbers import number_bits, parse_unsigned
from tests.support import pack_bits


def bits_buffer(bits: str) -> BitBuffer:
    return BitBuffer(bytearray(pack_bits(bits)), len(bits))


class BitBufferContractTests(unittest.TestCase):
    def assert_bits(self, actual: BitBuffer, expected: str):
        self.assertEqual(actual.bit_length, len(expected))
        self.assertEqual(bytes(actual.data), pack_bits(expected))

    def test_mixed_appends_match_bitstring_reference_at_every_alignment(self):
        rng = random.Random(0xF1A7)
        for alignment in range(8):
            prefix = "1" * alignment
            output = bits_buffer(prefix)
            expected = prefix
            for index in range(80):
                with self.subTest(alignment=alignment, step=index):
                    if index % 3 == 0:
                        value = rng.randrange(2)
                        output.append_bit(value)
                        expected += str(value)
                    elif index % 3 == 1:
                        value = rng.randrange(256)
                        output.append_byte(value)
                        expected += f"{value:08b}"
                    else:
                        bits = "".join(rng.choice("01") for _ in range(rng.randrange(33)))
                        source = bits_buffer(bits)
                        snapshot = bytes(source.data)
                        output.append_pattern(source)
                        expected += bits
                        self.assertEqual(bytes(source.data), snapshot)
                    self.assert_bits(output, expected)

    def test_successive_replacements_match_a_string_reference(self):
        rng = random.Random(0xC0DE)
        for case in range(250):
            expected = "".join(rng.choice("01") for _ in range(rng.randrange(1, 130)))
            output = bits_buffer(expected)
            for step in range(4):
                offset = rng.randrange(len(expected))
                width = rng.randrange(1, len(expected) - offset + 1)
                replacement = "".join(rng.choice("01") for _ in range(width))
                source = bits_buffer(replacement)
                snapshot = bytes(source.data)
                with self.subTest(case=case, step=step, offset=offset, width=width):
                    output.replace_pattern(offset, source, 1)
                    expected = expected[:offset] + replacement + expected[offset + width:]
                    self.assert_bits(output, expected)
                    self.assertEqual(bytes(source.data), snapshot)

    def test_self_append_preserves_all_original_bits(self):
        for width in range(40):
            expected = ("10110001" * 5)[:width]
            output = bits_buffer(expected)
            output.append_pattern(output)
            self.assert_bits(output, expected * 2)

    def test_byte_order_conversion_is_independent_of_output_alignment(self):
        rng = random.Random(0xB17)
        for alignment in range(8):
            for length in range(9):
                payload = bytes(rng.randrange(256) for _ in range(length))
                prefix = "1" * alignment
                source = BitBuffer(bytearray(payload), len(payload) * 8)
                for order, expected_bytes in ((ORDER_BE, payload), (ORDER_LE, payload[::-1])):
                    with self.subTest(alignment=alignment, length=length, order=order):
                        output = bits_buffer(prefix)
                        append_ordered(output, source, order, 1)
                        self.assert_bits(output, prefix + "".join(f"{byte:08b}" for byte in expected_bytes))
                        self.assertEqual(bytes(source.data), payload)

    def test_partial_byte_conversion_leaves_output_unchanged_on_error(self):
        for width in (1, 3, 7, 9, 15):
            for order in (ORDER_LE, ORDER_BE):
                with self.subTest(width=width, order=order):
                    output = bits_buffer("10101")
                    with self.assertRaises(FlatLangError):
                        append_ordered(output, bits_buffer("1" * width), order, 1)
                    self.assert_bits(output, "10101")


class NumberContractTests(unittest.TestCase):
    def test_radices_and_natural_width_match_integer_reference(self):
        rng = random.Random(0xC2026)
        values = [0, 1]
        for boundary in (8, 16, 32, 64, 128, 256, 512):
            values.extend(((1 << boundary) - 1, 1 << boundary))
        values.extend(rng.getrandbits(rng.randrange(513)) for _ in range(150))
        for value in values:
            significant_bytes = max(1, (value.bit_length() + 7) // 8)
            natural_bytes = 1 << (significant_bytes - 1).bit_length()
            for token in (str(value), hex(value), bin(value)):
                with self.subTest(token=token):
                    number = parse_unsigned(token)
                    self.assertEqual(number.natural_bits, natural_bytes * 8)
                    self.assertEqual(bytes(number.data), value.to_bytes(significant_bytes, "little"))
                    normalized = number_bits(number, number.natural_bits)
                    self.assertEqual(bytes(normalized.data), value.to_bytes(natural_bytes, "big"))
                    self.assertEqual(normalized.bit_length, natural_bytes * 8)

    def test_number_conversion_rejects_widths_below_its_natural_size(self):
        for token in ("0", "255", "256", "65536", "18446744073709551616"):
            with self.subTest(token=token):
                number = parse_unsigned(token)
                with self.assertRaises(ValueError):
                    number_bits(number, number.natural_bits - 1)
