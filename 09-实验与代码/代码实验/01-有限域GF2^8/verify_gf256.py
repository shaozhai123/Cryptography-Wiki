from __future__ import annotations

AES_POLYNOMIAL = 0x11B
AES_REDUCTION_CONSTANT = 0x1B


def xtime(value: int) -> int:
    value &= 0xFF
    shifted = (value << 1) & 0xFF
    if value & 0x80:
        shifted ^= AES_REDUCTION_CONSTANT
    return shifted


def gf_mul(left: int, right: int) -> int:
    result = 0
    multiplicand = left & 0xFF
    multiplier = right & 0xFF
    for _ in range(8):
        if multiplier & 1:
            result ^= multiplicand
        multiplicand = xtime(multiplicand)
        multiplier >>= 1
    return result


def gf_pow(base: int, exponent: int) -> int:
    result = 1
    factor = base
    while exponent:
        if exponent & 1:
            result = gf_mul(result, factor)
        factor = gf_mul(factor, factor)
        exponent >>= 1
    return result


def polynomial_remainder(dividend: int, divisor: int) -> int:
    if divisor == 0:
        raise ZeroDivisionError("polynomial divisor must be nonzero")
    remainder = dividend
    divisor_degree = divisor.bit_length() - 1
    while remainder and remainder.bit_length() - 1 >= divisor_degree:
        shift = remainder.bit_length() - 1 - divisor_degree
        remainder ^= divisor << shift
    return remainder


def assert_irreducible_aes_polynomial() -> None:
    for degree in range(1, 5):
        for divisor in range(1 << degree, 1 << (degree + 1)):
            if polynomial_remainder(AES_POLYNOMIAL, divisor) == 0:
                raise AssertionError(
                    f"AES polynomial is divisible by {divisor:#x}"
                )


def build_multiplication_table() -> list[list[int]]:
    return [
        [gf_mul(left, right) for right in range(256)]
        for left in range(256)
    ]


def verify_multiplication_table(table: list[list[int]]) -> None:
    for left in range(256):
        for right in range(256):
            product = table[left][right]
            if product != table[right][left]:
                raise AssertionError("multiplication is not commutative")
            if left and right and product == 0:
                raise AssertionError("nonzero zero divisor found")
            if table[left][1] != left:
                raise AssertionError("multiplicative identity failed")
            if table[left][0] != 0:
                raise AssertionError("zero multiplication failed")
    if any(xtime(value) != table[value][2] for value in range(256)):
        raise AssertionError("xtime disagrees with multiplication by 0x02")


def verify_inverses(table: list[list[int]]) -> None:
    for value in range(1, 256):
        inverses = [
            candidate
            for candidate in range(1, 256)
            if table[value][candidate] == 1
        ]
        if len(inverses) != 1:
            raise AssertionError(f"{value:#x} has {len(inverses)} inverses")
        if gf_pow(value, 255) != 1:
            raise AssertionError(f"{value:#x}^255 != 1")
        if gf_pow(value, 254) != inverses[0]:
            raise AssertionError(f"{value:#x}^254 != inverse")


def verify_field_axioms(table: list[list[int]]) -> None:
    for addend in range(256):
        if addend ^ addend != 0:
            raise AssertionError("additive inverse failed")

    for left in range(256):
        left_row = table[left]
        for right in range(256):
            left_right_row = table[left_row[right]]
            right_row = table[right]
            for third in range(256):
                if left_right_row[third] != left_row[right_row[third]]:
                    raise AssertionError("multiplicative associativity failed")
                if left_row[right ^ third] != (
                    left_row[right] ^ left_row[third]
                ):
                    raise AssertionError("left distributivity failed")


def verify_standard_examples(table: list[list[int]]) -> None:
    expected_xtime = [0xAE, 0x47, 0x8E, 0x07, 0x0E, 0x1C, 0x38]
    actual_xtime = []
    value = 0x57
    for _ in expected_xtime:
        value = xtime(value)
        actual_xtime.append(value)
    if actual_xtime != expected_xtime:
        raise AssertionError("FIPS 197 xtime example failed")

    if table[0x57][0x13] != 0xFE:
        raise AssertionError("FIPS 197 0x57 * 0x13 example failed")
    if table[0x57][0x83] != 0xC1:
        raise AssertionError("FIPS 197 0x57 * 0x83 example failed")
    if table[0x53][0xCA] != 0x01:
        raise AssertionError("0x53 inverse example failed")


def main() -> None:
    assert_irreducible_aes_polynomial()
    print("PASS irreducible: no monic divisor of degree 1..4")

    table = build_multiplication_table()
    verify_standard_examples(table)
    print("PASS FIPS 197 examples: xtime chain, 0x57*0x13=0xFE, 0x57*0x83=0xC1")
    print("PASS example inverse: 0x53^-1=0xCA")

    verify_multiplication_table(table)
    print("PASS multiplication table: 65536 pairs")

    verify_inverses(table)
    print("PASS inverses: 255/255 nonzero elements")

    verify_field_axioms(table)
    print("PASS associativity: 16777216 triples")
    print("PASS left distributivity: 16777216 triples")
    print("VERIFIED GF(2^8) with modulus 0x11B")


if __name__ == "__main__":
    main()
