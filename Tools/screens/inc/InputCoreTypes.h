#pragma once
#include "CoreMinimal.h"
struct FKey { std::string N; FKey(const char* n = "") : N(n) {} bool IsValid() const { return !N.empty(); } bool operator==(const FKey& o) const { return N == o.N; } }; struct EKeys { inline static const FKey Escape{ "Escape" }, Up{ "Up" }, Down{ "Down" }, Tab{ "Tab" }, Invalid{ "" }; };
