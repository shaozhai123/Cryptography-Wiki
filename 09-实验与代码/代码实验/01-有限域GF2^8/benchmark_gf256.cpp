// EDUCATIONAL CODE: not audited and not for production use.

#include "gf256.hpp"

#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>

int main() {
    constexpr std::uint32_t kIterations = 20'000'000U;
    volatile std::uint8_t checksum = 0;

    const auto start = std::chrono::steady_clock::now();
    for (std::uint32_t index = 0; index < kIterations; ++index) {
        const std::uint8_t left = static_cast<std::uint8_t>(
            (index * 157U + 17U) & 0xFFU
        );
        const std::uint8_t right = static_cast<std::uint8_t>(
            (index * 113U + 91U) & 0xFFU
        );
        checksum = static_cast<std::uint8_t>(
            checksum + crypto_lab::gf256::multiply(left, right)
        );
    }
    const auto end = std::chrono::steady_clock::now();

    const auto elapsed =
        std::chrono::duration_cast<std::chrono::nanoseconds>(end - start);
    const double nanoseconds_per_operation =
        static_cast<double>(elapsed.count()) /
        static_cast<double>(kIterations);

    std::cout << "iterations=" << kIterations << "\n";
    std::cout << "elapsed_ms="
              << std::fixed << std::setprecision(3)
              << static_cast<double>(elapsed.count()) / 1'000'000.0
              << "\n";
    std::cout << "ns_per_operation="
              << std::fixed << std::setprecision(3)
              << nanoseconds_per_operation << "\n";
    std::cout << "checksum=0x"
              << std::hex << std::uppercase
              << static_cast<unsigned int>(checksum) << "\n";
    return 0;
}
