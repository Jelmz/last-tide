// The messages the online server sends and expects. Same as server.js; no Unreal types.
#pragma once
#include <map>
#include <memory>
#include <string_view>
#include "LtRules.h"

namespace lt
{
// Just enough JSON to read what the server says. A broken message reads as null.
class Json
{
public:
	enum class Kind { Null, Bool, Number, Text, List, Object };
	static Json Parse(std::string_view Text);
	Kind K = Kind::Null;
	double N = 0;
	std::string S;
	std::vector<Json> A;
	std::map<std::string, Json, std::less<>> O;
	const Json& operator[](std::string_view Key) const;
	const Json& At(size_t I) const;
	size_t Size() const { return A.size(); }
	explicit operator bool() const { return K != Kind::Null; }
	double Num(double Else = 0) const { return K == Kind::Number || K == Kind::Bool ? N : Else; }
	int Int(int Else = 0) const;
	bool Yes() const { return K == Kind::Bool && N != 0; }
};
std::string Quote(std::string_view Text);

struct Member { std::string Name; Cls C = Cls::Mill; int Team = 0; bool Host = false, You = false, Ready = false; };
struct Room { std::string Code, Phase; bool Public = false, Bots = true, Able = false, Go = false; int Wait = -1, Goal = 5; std::array<int, 2> Wins{}; std::vector<Member> Members; };
struct Opening { int You = -1, Goal = 5, Round = 1; std::string Was; std::vector<Seat> Roster; std::array<int, 2> Wins{}; };
struct Ending { int Winner = -1, Goal = 5, Round = 1; bool Final = false; double Wait = 0; std::array<int, 2> Wins{}; std::vector<Score> Stats; };

Cls ClassOf(std::string_view Id);
bool ReadSnapshot(const Json& M, Snapshot& Out);
Opening ReadOpening(const Json& M);
Ending ReadEnding(const Json& M);
Room ReadRoom(const Json& M);
std::vector<Seat> ReadRoster(const Json& List);

std::string SayJoin(std::string_view Id, std::string_view Name, Cls C, std::string_view Mode, std::string_view Code);
std::string SayInput(const Input& In, int Seq);
}
