// SHA-256, as text. The leaderboard knows a player by this mark of their id, never by the id itself. No Unreal types.
#pragma once
#include <array>
#include <cstdint>
#include <string>

namespace lt
{
inline std::string Sha256(std::string M)
{
	// The first 32 bits of what follows the point in the cube roots of the first 64 primes.
	static constexpr std::uint32_t K[64] = {
		0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
		0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
		0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
		0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2 };
	std::array<std::uint32_t, 8> H = { 0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19 };
	const std::uint64_t Bits = static_cast<std::uint64_t>(M.size()) * 8;
	M += static_cast<char>(0x80); while (M.size() % 64 != 56) M += '\0';
	for (int I = 7; I >= 0; --I) M += static_cast<char>(Bits >> (I * 8) & 255);
	const auto Turn = [](std::uint32_t V, int N) { return V >> N | V << (32 - N); };
	for (size_t At = 0; At < M.size(); At += 64)
	{
		std::array<std::uint32_t, 64> W{};
		for (size_t I = 0; I < 16; ++I) for (size_t J = 0; J < 4; ++J) W[I] = W[I] << 8 | static_cast<unsigned char>(M[At + I * 4 + J]);
		for (size_t I = 16; I < 64; ++I) W[I] = W[I - 16] + (Turn(W[I - 15], 7) ^ Turn(W[I - 15], 18) ^ W[I - 15] >> 3) + W[I - 7] + (Turn(W[I - 2], 17) ^ Turn(W[I - 2], 19) ^ W[I - 2] >> 10);
		auto Q = H;
		for (size_t I = 0; I < 64; ++I)
		{
			const std::uint32_t A = Q[7] + (Turn(Q[4], 6) ^ Turn(Q[4], 11) ^ Turn(Q[4], 25)) + ((Q[4] & Q[5]) ^ (~Q[4] & Q[6])) + K[I] + W[I], B = (Turn(Q[0], 2) ^ Turn(Q[0], 13) ^ Turn(Q[0], 22)) + ((Q[0] & Q[1]) ^ (Q[0] & Q[2]) ^ (Q[1] & Q[2]));
			Q = { A + B, Q[0], Q[1], Q[2], Q[3] + A, Q[4], Q[5], Q[6] };
		}
		for (size_t I = 0; I < 8; ++I) H[I] += Q[I];
	}
	std::string Out; for (const std::uint32_t V : H) for (int I = 28; I >= 0; I -= 4) Out += "0123456789abcdef"[V >> I & 15];
	return Out;
}
}
