#pragma once
#include <filesystem>
#include <cstring>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <map>
#include <memory>
#include <string>
#include <vector>
typedef int32_t int32; typedef uint32_t uint32; typedef int64_t int64; typedef uint8_t uint8; typedef uint16_t uint16; typedef char TCHAR;
#define TEXT(x) x
#define PI 3.14159265358979
#define TWO_PI 6.28318530717959
#define HALF_PI 1.5707963267949
#define UTF8_TO_TCHAR(x) (x)
#define check(x)
template<class T> T&& MoveTemp(T& t) { return static_cast<T&&>(t); }
struct FMath {
 template<class T> static T Min3(T a, T b, T c) { return std::min(a, std::min(b, c)); }
 template<class T> static T Clamp(T a, T b, T c) { return a < b ? b : a > c ? c : a; } template<class T> static T Max(T a, T b) { return a > b ? a : b; } template<class T> static T Min(T a, T b) { return a < b ? a : b; }
 static double Clamp(double a, double b, double c) { return a < b ? b : a > c ? c : a; }
 static double Sin(double x) { return sin(x); } static double Cos(double x) { return cos(x); } static double Pow(double a, double b) { return pow(a, b); } static double Exp(double a) { return exp(a); } static double Fmod(double a, double b) { return fmod(a, b); } static double Sqrt(double a) { return sqrt(a); } static double Square(double a) { return a * a; }
 template<class T> static T Abs(T a) { return a < 0 ? -a : a; } static int32 RoundToInt(double a) { return int32(floor(a + .5)); } static double FloorToDouble(double x) { return std::floor(x); } static double Frac(double x) { return x - std::floor(x); } static double RoundToDouble(double a) { return floor(a + .5); } static int32 CeilToInt(double a) { return int32(ceil(a)); } static int32 FloorToInt(double a) { return int32(floor(a)); }
 template<class T, class K> static T Lerp(const T& a, const T& b, K k) { return T(a + (b - a) * k); }
};
struct FVector2D { FVector2D operator/(const FVector2D& o) const { return { X / o.X, Y / o.Y }; } double X = 0, Y = 0; static double Distance(const FVector2D& a, const FVector2D& b) { return std::hypot(a.X - b.X, a.Y - b.Y); } FVector2D() {} FVector2D(double x, double y) : X(x), Y(y) {} FVector2D operator+(const FVector2D& o) const { return { X + o.X, Y + o.Y }; } FVector2D operator-(const FVector2D& o) const { return { X - o.X, Y - o.Y }; } FVector2D operator*(double k) const { return { X * k, Y * k }; } FVector2D operator/(double k) const { return { X / k, Y / k }; } FVector2D& operator+=(const FVector2D& o) { X += o.X; Y += o.Y; return *this; } bool operator==(const FVector2D& o) const { return X == o.X && Y == o.Y; } static const FVector2D ZeroVector; };
inline const FVector2D FVector2D::ZeroVector;
struct FVector2f { float X = 0, Y = 0; FVector2f() {} FVector2f(float x, float y) : X(x), Y(y) {} explicit FVector2f(const FVector2D& v) : X(float(v.X)), Y(float(v.Y)) {} };
struct FVector { double X = 0, Y = 0, Z = 0; FVector() {} FVector(double x, double y, double z) : X(x), Y(y), Z(z) {} FVector operator-(const FVector& o) const { return { X - o.X, Y - o.Y, Z - o.Z }; } FVector operator+(const FVector& o) const { return { X + o.X, Y + o.Y, Z + o.Z }; } FVector operator*(double k) const { return { X * k, Y * k, Z * k }; } double operator|(const FVector& o) const { return X * o.X + Y * o.Y + Z * o.Z; } FVector GetSafeNormal() const { double l = sqrt(*this | *this); return { X / l, Y / l, Z / l }; } static const FVector ZeroVector, ForwardVector, RightVector, UpVector; };
inline const FVector FVector::ZeroVector(0, 0, 0), FVector::ForwardVector(1, 0, 0), FVector::RightVector(0, 1, 0), FVector::UpVector(0, 0, 1);
struct FColor { uint8 R = 0, G = 0, B = 0, A = 255; FColor() {} FColor(int r, int g, int b, int a = 255) : R(r), G(g), B(b), A(a) {} };
struct FLinearColor { float R = 0, G = 0, B = 0, A = 1; FLinearColor() {} FLinearColor(double r, double g, double b, double a = 1) : R(r), G(g), B(b), A(a) {}
 static float In(int v) { double c = v / 255.; return c <= .04045 ? c / 12.92 : pow((c + .055) / 1.055, 2.4); } FLinearColor(const FColor& c) : R(In(c.R)), G(In(c.G)), B(In(c.B)), A(c.A / 255.f) {}
 static int Ot(double c) { c = c < 0 ? 0 : c > 1 ? 1 : c; c = c <= .0031308 ? c * 12.92 : 1.055 * pow(c, 1 / 2.4) - .055; return int(c * 255 + .5); } FColor ToFColor(bool) const { return FColor(Ot(R), Ot(G), Ot(B), int(FMath::Clamp(A, 0.f, 1.f) * 255 + .5)); }
 FLinearColor operator+(const FLinearColor& o) const { return { R + o.R, G + o.G, B + o.B, A + o.A }; } FLinearColor operator-(const FLinearColor& o) const { return { R - o.R, G - o.G, B - o.B, A - o.A }; } FLinearColor operator*(double k) const { return { R * k, G * k, B * k, A * k }; } static const FLinearColor White, Black; };
inline const FLinearColor FLinearColor::White(1, 1, 1), FLinearColor::Black(0, 0, 0);
template<int N> struct TInlineAllocator {}; struct FDefA {};
template<class T, class Al = FDefA> struct TArray : std::vector<T> { using B = std::vector<T>; TArray() {} TArray(std::initializer_list<T> l) : B(l) {}
 int32 Num() const { return int32(B::size()); } int32 Add(const T& t) { B::push_back(t); return Num() - 1; } void Reserve(int32 n) { B::reserve(n); } void Reset(int32 = 0) { B::clear(); } void SetNum(int32 n) { B::resize(n); } void Init(const T& t, int32 n) { B::assign(n, t); } T& Last() { return B::back(); } const T& Last() const { return B::back(); }
 void Append(std::initializer_list<T> l) { B::insert(B::end(), l); } bool IsValidIndex(int32 i) const { return i >= 0 && i < Num(); } void RemoveAt(int32 i) { B::erase(B::begin() + i); } template<class F> void Sort(F f) { std::stable_sort(B::begin(), B::end(), f); } template<class F> void RemoveAll(F f) { B::erase(std::remove_if(B::begin(), B::end(), f), B::end()); } bool IsEmpty() const { return B::empty(); } const T* GetData() const { return B::data(); } template<class F> const T* FindByPredicate(F f) const { for (auto& q : *this) if (f(q)) return &q; return nullptr; } template<class F> bool ContainsByPredicate(F f) const { return FindByPredicate(f) != nullptr; } int32 Find(const T& t) const { for (int32 i = 0; i < Num(); i++) if ((*this)[i] == t) return i; return -1; } };
struct FString { std::string S; FString() {} FString(const char* s) : S(s ? s : "") {} explicit FString(const std::string& s) : S(s) {}
 const char* operator*() const { return S.c_str(); } FString operator+(const FString& o) const { return FString(S + o.S); } FString operator+(const char* o) const { return FString(S + o); } FString& operator+=(const FString& o) { S += o.S; return *this; } bool operator==(const FString& o) const { return S == o.S; } bool operator==(const char* o) const { return S == o; } bool operator!=(const FString& o) const { return S != o.S; } bool operator<(const FString& o) const { return S < o.S; } FString operator/(const char* o) const { return FString(S + "/" + o); }
 int32 Len() const { return int32(S.size()); } bool StartsWith(const FString& o) const { return S.rfind(o.S, 0) == 0; } char operator[](int i) const { return S[i]; } bool EndsWith(const char* t) const { const size_t n = strlen(t); return S.size() >= n && !S.compare(S.size() - n, n, t); } bool IsEmpty() const { return S.empty(); } void Reset() { S.clear(); } FString Left(int32 n) const { return FString(S.substr(0, n)); } void LeftChopInline(int32 n) { S.resize(S.size() - n); } void AppendChar(char c) { S += c; } void InsertAt(int32 i, const char* t) { S.insert(i, t); } void ToUpperInline() { for (char& c : S) c = toupper(c); } FString TrimStartAndEnd() const { return *this; } const char* begin() const { return S.data(); } const char* end() const { return S.data() + S.size(); }
 int32 ParseIntoArray(TArray<FString>& o, const char* d) const { o.Reset(); size_t a = 0; while (a <= S.size()) { size_t b = S.find(d, a); if (b == std::string::npos) b = S.size(); if (b > a) o.Add(FString(S.substr(a, b - a))); a = b + 1; } return o.Num(); }
 template<class... A> static FString Printf(const char* f, A... a) { char b[2048]; snprintf(b, sizeof b, f, a...); return FString(b); } static FString FromInt(int32 n) { return FString(std::to_string(n)); } static FString Join(const TArray<FString>& a, const char* d) { std::string s; for (auto& q : a) { if (s.size()) s += d; s += q.S; } return FString(s); } };
inline FString operator+(const char* a, const FString& b) { return FString(a) + b; }
struct FName { std::string S; FName() {} FName(const char* s) : S(s) {} FName(const FString& s) : S(s.S) {} bool IsNone() const { return S.empty(); } bool operator==(const FName& o) const { return S == o.S; } FString ToString() const { return FString(S); } }; inline const FName NAME_None;
template<class K, class V> struct TPair { K Key; V Value; };
template<class K, class V> struct TMap { std::vector<TPair<K, V>> D; const V* Find(const K& k) const { for (auto& q : D) if (q.Key == k) return &q.Value; return nullptr; } V* Find(const K& k) { for (auto& q : D) if (q.Key == k) return &q.Value; return nullptr; } V& Add(const K& k, const V& v) { if (V* p = Find(k)) return *p = v; D.reserve(256); D.push_back({ k, v }); return D.back().Value; } V& FindOrAdd(const K& k, const V& v = V()) { if (V* p = Find(k)) return *p; return Add(k, v); } V FindRef(const K& k) const { const V* p = Find(k); return p ? *p : V(); } void Remove(const K& k) { for (size_t i = 0; i < D.size(); i++) if (D[i].Key == k) { D.erase(D.begin() + i); return; } } void Reset() { D.clear(); } template<class A> void GetKeys(A& a) const { for (auto& q : D) a.Add(q.Key); } auto begin() { return D.begin(); } auto end() { return D.end(); } auto begin() const { return D.begin(); } auto end() const { return D.end(); } int32 Num() const { return int32(D.size()); } };
template<class K> struct TSet { std::vector<K> D; void Add(const K& k) { if (!Contains(k)) D.push_back(k); } bool Contains(const K& k) const { return std::find(D.begin(), D.end(), k) != D.end(); } void Reset() { D.clear(); } };
struct FBox2D { FVector2D Min, Max; bool bOk = false; FBox2D() {} FBox2D(FVector2D a, FVector2D b) : Min(a), Max(b), bOk(true) {} bool IsInside(const FVector2D& p) const { return p.X > Min.X && p.X < Max.X && p.Y > Min.Y && p.Y < Max.Y; } bool Intersect(const FBox2D& o) const { return !(Min.X > o.Max.X || o.Min.X > Max.X || Min.Y > o.Max.Y || o.Min.Y > Max.Y); } FBox2D Overlap(const FBox2D& o) const { return FBox2D({ std::max(Min.X, o.Min.X), std::max(Min.Y, o.Min.Y) }, { std::min(Max.X, o.Max.X), std::min(Max.Y, o.Max.Y) }); } FVector2D GetCenter() const { return (Min + Max) * .5; } };
template<class F> using TFunction = std::function<F>; template<class T> struct TSharedPtr : std::shared_ptr<T> { using std::shared_ptr<T>::shared_ptr; TSharedPtr() {} TSharedPtr(const std::shared_ptr<T>& p) : std::shared_ptr<T>(p) {} T* Get() const { return this->get(); } void Reset() { this->reset(); } }; template<class T> struct TSharedRef : std::shared_ptr<T> { TSharedRef(const std::shared_ptr<T>& p) : std::shared_ptr<T>(p) {} template<class Q> TSharedRef(const TSharedRef<Q>& p) : std::shared_ptr<T>(p) {} }; template<class T> using TUniquePtr = std::unique_ptr<T>; template<class T> using TObjectPtr = T*; template<class T> using TWeakPtr = std::weak_ptr<T>;
template<class T, class... A> TSharedRef<T> MakeShared(A&&... a) { return TSharedRef<T>(std::make_shared<T>(std::forward<A>(a)...)); }
template<class T> struct TWeakObjectPtr { T* P = nullptr; TWeakObjectPtr() {} TWeakObjectPtr(T* p) : P(p) {} T* Get() const { return P; } T* operator->() const { return P; } };
struct UTexture2D { std::string Id; };
