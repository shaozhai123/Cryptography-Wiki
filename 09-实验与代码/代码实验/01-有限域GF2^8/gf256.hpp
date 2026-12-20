// EDUCATIONAL CODE: not audited and not for production use.
#pragma once

#include <cstdint>

namespace crypto_lab::gf256 {

inline constexpr std::uint16_t kAesPolynomial = 0x11B;
inline constexpr std::uint8_t kReductionConstant = 0x1B;

inline std::uint8_t xtime(std::uint8_t value) {
    const std::uint16_t shifted =
        static_cast<std::uint16_t>(static_cast<std::uint16_t>(value) << 1U) &
        0xFFU;
    if ((value & 0x80U) != 0U) {
        return static_cast<std::uint8_t>(shifted ^ kReductionConstant);
    }
    return static_cast<std::uint8_t>(shifted);
}

inline std::uint8_t multiply(std::uint8_t left, std::uint8_t right) {
    std::uint8_t result = 0;
    std::uint8_t multiplicand = left;
    std::uint8_t multiplier = right;

    for (int bit = 0; bit < 8; ++bit) {
        if ((multiplier & 0x01U) != 0U) {
            result = static_cast<std::uint8_t>(result ^ multiplicand);
        }
        multiplicand = xtime(multiplicand);
        multiplier = static_cast<std::uint8_t>(multiplier >> 1U);
    }
    return result;
}

inline std::uint8_t power(std::uint8_t base, unsigned int exponent) {
    std::uint8_t result = 1;
    std::uint8_t factor = base;
    while (exponent != 0U) {
        if ((exponent & 1U) != 0U) {
            result = multiply(result, factor);
        }
        factor = multiply(factor, factor);
        exponent >>= 1U;
    }
    return result;
}

inline std::uint8_t inverse(std::uint8_t value) {
    if (value == 0U) {
        return 0U;
    }
    return power(value, 254U);
}

}  // namespace crypto_lab::gf256
