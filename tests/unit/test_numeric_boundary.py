"""Targeted regressions for malformed numeric input at the fixture boundary."""
import unittest

from bank_agent.fixtures import FixtureError, parse_json


class NumericBoundaryTests(unittest.TestCase):
    def test_large_integer_uses_typed_boundary_error(self):
        with self.assertRaisesRegex(FixtureError, "invalid_fixture_json"):
            parse_json(b'{"value":' + b'1' * 5000 + b'}')

    def test_exponent_overflow_cannot_produce_infinity(self):
        for number in [b'1e400', b'-1e400']:
            with self.subTest(number=number):
                with self.assertRaisesRegex(FixtureError, "nonfinite_json_number"):
                    parse_json(b'{"value":' + number + b'}')
        self.assertEqual(parse_json(b'{"value":1.25}'), {"value": 1.25})


if __name__ == "__main__":
    unittest.main()
