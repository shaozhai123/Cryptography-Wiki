// EDUCATIONAL CODE: not audited and not for production use.

#include "gf256.hpp"

#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using crypto_lab::gf256::kAesPolynomial;
using crypto_lab::gf256::multiply;
using crypto_lab::gf256::power;
using crypto_lab::gf256::xtime;

struct TestVector {
    std::string operation;
    std::uint8_t left;
    std::uint8_t right;
    std::uint8_t expected;
    std::string note;
};

std::uint8_t parse_hex_byte(const std::string& text) {
    std::size_t consumed = 0;
    const unsigned long value = std::stoul(text, &consumed, 0);
    if (consumed != text.size() || value > 0xFFUL) {
        throw std::runtime_error("invalid byte: " + text);
    }
    return static_cast<std::uint8_t>(value);
}

std::vector<TestVector> load_vectors(const std::string& path) {
    std::ifstream input(path);
    if (!input) {
        throw std::runtime_error("cannot open test vector file");
    }

    std::string header;
    std::getline(input, header);
    if (header != "operation\tinput_a\tinput_b\texpected\tnote") {
        throw std::runtime_error("unexpected TSV header");
    }

    std::vector<TestVector> vectors;
    std::string line;
    while (std::getline(input, line)) {
        if (line.empty()) {
            continue;
        }
        std::istringstream fields(line);
        std::string operation;
        std::string left;
        std::string right;
        std::string expected;
        std::string note;
        if (!std::getline(fields, operation, '\t') ||
            !std::getline(fields, left, '\t') ||
            !std::getline(fields, right, '\t') ||
            !std::getline(fields, expected, '\t') ||
            !std::getline(fields, note, '\t')) {
            throw std::runtime_error("malformed vector line: " + line);
        }
        vectors.push_back({
            operation,
            parse_hex_byte(left),
            parse_hex_byte(right),
            parse_hex_byte(expected),
            note,
        });
    }
    if (vectors.empty()) {
        throw std::runtime_error("no vectors loaded");
    }
    return vectors;
}

std::uint16_t polynomial_remainder(
    std::uint16_t dividend,
    std::uint16_t divisor
) {
    if (divisor == 0U) {
        throw std::runtime_error("zero polynomial divisor");
    }

    std::uint16_t remainder = dividend;
    const auto degree = [](std::uint16_t value) {
        int result = -1;
        while (value != 0U) {
            value = static_cast<std::uint16_t>(value >> 1U);
            ++result;
        }
        return result;
    };

    const int divisor_degree = degree(divisor);
    while (remainder != 0U && degree(remainder) >= divisor_degree) {
        const int shift = degree(remainder) - divisor_degree;
        remainder = static_cast<std::uint16_t>(
            remainder ^ static_cast<std::uint16_t>(divisor << shift)
        );
    }
    return remainder;
}

void verify_irreducibility() {
    for (int degree = 1; degree <= 4; ++degree) {
        const unsigned int begin = 1U << degree;
        const unsigned int end = 1U << (degree + 1);
        for (unsigned int divisor = begin; divisor < end; ++divisor) {
            if (polynomial_remainder(
                    kAesPolynomial,
                    static_cast<std::uint16_t>(divisor)
                ) == 0U) {
                throw std::runtime_error("AES polynomial is reducible");
            }
        }
    }
    std::cout
        << "PASS irreducible: no monic divisor of degree 1..4\n";
}

void verify_shared_vectors(
    const std::vector<TestVector>& vectors
) {
    for (const auto& vector : vectors) {
        std::uint8_t actual = 0;
        if (vector.operation == "add") {
            actual = static_cast<std::uint8_t>(vector.left ^ vector.right);
        } else if (vector.operation == "xtime") {
            actual = xtime(vector.left);
        } else if (vector.operation == "mul") {
            actual = multiply(vector.left, vector.right);
        } else {
            throw std::runtime_error(
                "unsupported operation: " + vector.operation
            );
        }

        if (actual != vector.expected) {
            throw std::runtime_error("shared vector failed: " + vector.note);
        }
    }
    std::cout
        << "PASS shared vectors: " << vectors.size()
        << "/" << vectors.size() << "\n";
}

void verify_multiplication_properties() {
    std::array<std::array<std::uint8_t, 256>, 256> table{};

    for (unsigned int left = 0; left < 256U; ++left) {
        for (unsigned int right = 0; right < 256U; ++right) {
            table[left][right] = multiply(
                static_cast<std::uint8_t>(left),
                static_cast<std::uint8_t>(right)
            );
        }
    }

    for (unsigned int left = 0; left < 256U; ++left) {
        for (unsigned int right = 0; right < 256U; ++right) {
            const std::uint8_t product =
                table[left][right];
            if (product != table[right][left]) {
                throw std::runtime_error(
                    "multiplication is not commutative"
                );
            }
            if (left != 0U && right != 0U && product == 0U) {
                throw std::runtime_error("nonzero zero divisor found");
            }
            if (table[left][1] != left || table[left][0] != 0U) {
                throw std::runtime_error(
                    "identity or zero multiplication failed"
                );
            }
            if (xtime(static_cast<std::uint8_t>(left)) !=
                table[left][2]) {
                throw std::runtime_error("xtime mismatch");
            }
        }
    }
    std::cout << "PASS multiplication table: 65536 pairs\n";

    for (unsigned int value = 1; value < 256U; ++value) {
        const std::uint8_t typed = static_cast<std::uint8_t>(value);
        const std::uint8_t inverse = crypto_lab::gf256::inverse(typed);
        if (table[value][inverse] != 1U) {
            throw std::runtime_error("inverse check failed");
        }
        if (power(typed, 255U) != 1U ||
            power(typed, 254U) != inverse) {
            throw std::runtime_error("Fermat inverse identity failed");
        }
    }
    std::cout << "PASS inverses: 255/255 nonzero elements\n";

    for (unsigned int left = 0; left < 256U; ++left) {
        const auto& left_row = table[left];
        for (unsigned int right = 0; right < 256U; ++right) {
            const auto& left_right_row = table[left_row[right]];
            const auto& right_row = table[right];
            for (unsigned int third = 0; third < 256U; ++third) {
                if (left_right_row[third] !=
                    left_row[right_row[third]]) {
                    throw std::runtime_error(
                        "multiplicative associativity failed"
                    );
                }
                if (left_row[right ^ third] !=
                    static_cast<std::uint8_t>(
                        left_row[right] ^ left_row[third]
                    )) {
                    throw std::runtime_error(
                        "left distributivity failed"
                    );
                }
            }
        }
    }
    std::cout << "PASS associativity: 16777216 triples\n";
    std::cout << "PASS left distributivity: 16777216 triples\n";
}

}  // namespace

int main() {
    try {
        verify_irreducibility();
        verify_shared_vectors(load_vectors("test_vectors.tsv"));
        verify_multiplication_properties();
        std::cout << "VERIFIED GF(2^8) C++17 educational implementation\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "FAIL: " << error.what() << "\n";
        return 1;
    }
}
