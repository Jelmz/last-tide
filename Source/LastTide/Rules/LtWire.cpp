#include "LtWire.h"
#include <charconv>
#include <cmath>
#include <cstdio>

namespace lt
{
namespace
{
const Json Nothing;

struct Reader
{
	std::string_view T;
	size_t I = 0;
	bool Bad = false;
	void Skip() { while (I < T.size() && (T[I] == ' ' || T[I] == '\n' || T[I] == '\r' || T[I] == '\t')) ++I; }
	bool Take(char C) { Skip(); if (I < T.size() && T[I] == C) { ++I; return true; } return false; }
	bool Word(std::string_view W) { if (T.substr(I, W.size()) != W) return false; I += W.size(); return true; }
	unsigned Hex()
	{
		unsigned V = 0;
		if (I + 4 > T.size() || std::from_chars(T.data() + I, T.data() + I + 4, V, 16).ptr != T.data() + I + 4) { Bad = true; return 0; }
		I += 4; return V;
	}
	static void Put(std::string& S, unsigned C)
	{
		const auto Add = [&S](unsigned B) { S += static_cast<char>(static_cast<unsigned char>(B)); };
		if (C < 0x80) Add(C);
		else if (C < 0x800) { Add(0xC0 | (C >> 6)); Add(0x80 | (C & 63)); }
		else if (C < 0x10000) { Add(0xE0 | (C >> 12)); Add(0x80 | ((C >> 6) & 63)); Add(0x80 | (C & 63)); }
		else { Add(0xF0 | (C >> 18)); Add(0x80 | ((C >> 12) & 63)); Add(0x80 | ((C >> 6) & 63)); Add(0x80 | (C & 63)); }
	}
	std::string Text()
	{
		std::string S;
		while (I < T.size() && T[I] != '"')
		{
			if (T[I] != '\\') { S += T[I++]; continue; }
			if (++I >= T.size()) break;
			const char C = T[I++];
			switch (C)
			{
			case 'n': S += '\n'; break; case 't': S += '\t'; break; case 'r': S += '\r'; break; case 'b': S += '\b'; break; case 'f': S += '\f'; break;
			case 'u':
			{
				unsigned U = Hex();
				if (U >= 0xD800 && U < 0xDC00 && Word("\\u")) U = 0x10000 + ((U - 0xD800) << 10) + (Hex() - 0xDC00);
				Put(S, U); break;
			}
			default: S += C;
			}
		}
		if (I >= T.size()) Bad = true; else ++I;
		return S;
	}
	Json Value(int Deep)
	{
		Json V; Skip();
		if (Bad || I >= T.size() || Deep > 32) { Bad = true; return V; }
		if (Take('{'))
		{
			V.K = Json::Kind::Object;
			if (Take('}')) return V;
			do
			{
				if (!Take('"')) { Bad = true; return V; }
				std::string Key = Text();
				if (!Take(':')) { Bad = true; return V; }
				V.O[std::move(Key)] = Value(Deep + 1);
			} while (!Bad && Take(','));
			if (!Take('}')) Bad = true;
		}
		else if (Take('['))
		{
			V.K = Json::Kind::List;
			if (Take(']')) return V;
			do V.A.push_back(Value(Deep + 1)); while (!Bad && Take(','));
			if (!Take(']')) Bad = true;
		}
		else if (Take('"')) { V.K = Json::Kind::Text; V.S = Text(); }
		else if (Word("true")) { V.K = Json::Kind::Bool; V.N = 1; }
		else if (Word("false")) V.K = Json::Kind::Bool;
		else if (!Word("null"))
		{
			const auto R = std::from_chars(T.data() + I, T.data() + T.size(), V.N);
			if (R.ec != std::errc()) { Bad = true; return V; }
			V.K = Json::Kind::Number; I = static_cast<size_t>(R.ptr - T.data());
		}
		return V;
	}
};

template <class T> std::optional<T> Maybe(const Json& J, T (*Read)(const Json&)) { return J ? std::optional<T>(Read(J)) : std::nullopt; }
Press ReadPress(const Json& J) { return { J["sk"].Int(), J["ax"].Num(), J["ay"].Num() }; }
Vec ReadVec(const Json& J) { return { J["x"].Num(), J["y"].Num() }; }
Act ReadAct(const Json& J) { Act A; A.Sk = J["sk"].Int(); A.Tg = J["tg"].Int(-1); A.Ax = J["ax"].Num(); A.Ay = J["ay"].Num(); A.T = J["t"].Num(); A.N = J["n"].Int(); return A; }
Whirl ReadWhirl(const Json& J) { Whirl W; W.X = J["x"].Num(); W.Y = J["y"].Num(); W.T = J["t"].Num(); W.Age = J["age"].Num(); W.N = J["n"].Int(-1); return W; }
VaultState ReadVault(const Json& J) { return { J["t"].Num(), J["d"].Num(1), J["h"].Num(), J["x0"].Num(), J["y0"].Num(), J["x1"].Num(), J["y1"].Num() }; }
Input ReadInput(const Json& J) { return { J["ax"].Num(), J["ay"].Num(), J["b"].Int(), J["n"].Int(), J["sk"].Int(), J["tg"].Int(-1) }; }
OwnState ReadOwn(const Json& J)
{
	OwnState U;
	U.X = J["x"].Num(); U.Y = J["y"].Num(); U.Face = J["face"].Num(); U.N = J["n"].Int(); U.Sk = J["sk"].Int(); U.Lock = J["lock"].Int(-1); U.Spent = J["spent"].Yes();
	U.Pressed = Maybe(J["press"], ReadPress); U.Dest = Maybe(J["dest"], ReadVec); U.Doing = Maybe(J["act"], ReadAct); U.Spin = Maybe(J["whirl"], ReadWhirl); U.Jump = Maybe(J["vault"], ReadVault);
	U.Atk = J["atk"].Num(); U.Spun = J["spun"].Num();
	for (size_t I = 0; I < U.Cd.size(); ++I) U.Cd[I] = J["cd"].At(I).Num();
	U.Stun = J["stun"].Num(); U.StunSafe = J["stunSafe"].Num(); U.Rec = J["rec"].Num(); U.Swirl = J["swirl"].Num(); U.Storm = J["storm"].Num(); U.bWet = J["wet"].Yes(); U.In = ReadInput(J["input"]);
	return U;
}
Skill SkillNamed(std::string_view S) { for (int I = 0; I < static_cast<int>(Skill::Count); ++I) if (S == SkillIds[I]) return static_cast<Skill>(I); return Skill::Count; }

bool ReadEvent(const Json& J, Event& E)
{
	const std::string& T = J.At(0).S;
	const auto N = [&J](size_t I) { return J.At(I).Num(); };
	const auto I = [&J](size_t K) { return J.At(K).Int(-1); };
	E = Event();
	const auto Spot = [&](Ev K, size_t At = 1) { E.E = K; E.X = N(At); E.Y = N(At + 1); };
	if (T == "cast") { E.E = Ev::Cast; E.A = I(1); E.B = I(2); }
	else if (T == "hit") { Spot(Ev::Hit); E.Amt = N(3); E.A = I(4); E.B = I(5); }
	else if (T == "kill") { Spot(Ev::Kill, 3); E.B = I(1); E.A = I(2); }
	else if (T == "stun") { E.E = Ev::Stun; E.A = I(1); }
	else if (T == "tele") { Spot(Ev::Tele); E.X2 = N(3); E.Y2 = N(4); E.A = I(5); }
	else if (T == "boom") { Spot(Ev::Land, 2); E.Amt = N(4); E.A = I(5); }
	else if (T == "puff") Spot(Ev::Puff);
	else if (T == "block") Spot(Ev::Block);
	else if (T == "phit") { Spot(Ev::PetHit); E.Amt = N(3); E.A = I(4); }
	else if (T == "pet") Spot(Ev::PetCrash);
	else if (T == "petdead") Spot(Ev::PetDead);
	else if (T == "swell") { Spot(Ev::Swell); E.A = I(3); }
	else if (T == "zap") { Spot(Ev::Zap); E.X2 = N(3); E.Y2 = N(4); E.A = I(5); }
	else if (T == "burst") { Spot(Ev::Burst, 2); E.A = I(4); E.K = SkillNamed(J.At(1).S); }
	else if (T == "bite") { Spot(Ev::Bite, 2); E.A = I(1); }
	else return false; // from a newer server: nothing to show
	return true;
}
std::array<int, 2> ReadWins(const Json& J) { return { J.At(0).Int(), J.At(1).Int() }; }
}

Json Json::Parse(std::string_view Text) { Reader R{ Text }; Json J = R.Value(0); R.Skip(); return R.Bad || R.I != Text.size() ? Json() : J; }
const Json& Json::operator[](std::string_view Key) const { const auto F = O.find(Key); return F == O.end() ? Nothing : F->second; }
const Json& Json::At(size_t I) const { return I < A.size() ? A[I] : Nothing; }
int Json::Int(int Else) const { return K == Kind::Number && std::abs(N) < 2e9 ? static_cast<int>(N) : Else; }
std::string Quote(std::string_view Text)
{
	std::string S = "\"";
	for (const char C : Text)
	{
		if (C == '"' || C == '\\') { S += '\\'; S += C; }
		else if (static_cast<unsigned char>(C) >= 0x20) S += C;
	}
	return S + "\"";
}

Cls ClassOf(std::string_view Id) { for (int I = 0; I < static_cast<int>(Cls::Count); ++I) if (Id == ClsIds[I]) return static_cast<Cls>(I); return Cls::Mill; }
std::vector<Seat> ReadRoster(const Json& List)
{
	std::vector<Seat> R;
	for (const Json& Q : List.A) R.push_back({ Q["name"].S, ClassOf(Q["cls"].S), Q["team"].Int(), Q["bot"].Yes() });
	return R;
}
bool ReadSnapshot(const Json& M, Snapshot& Out)
{
	if (M["k"].K != Json::Kind::Number || M["u"].K != Json::Kind::List) return false;
	Out = Snapshot(); Out.K = M["k"].N;
	for (const Json& Q : M["u"].A)
	{
		UnitRow R{ Q.At(0).Num(), Q.At(1).Num(), Q.At(2).Num(), Q.At(3).Num(), Q.At(4).Int(), Q.At(5).Num(), {}, Q.At(7).Num(), Q.At(8).Int(-1), Q.At(9).Num() };
		for (size_t I = 0; I < R.Cd.size(); ++I) R.Cd[I] = Q.At(6).At(I).Num();
		Out.U.push_back(R);
	}
	for (const Json& Q : M["p"].A) Out.P.push_back({ Q.At(0).Int(), SkillNamed(Q.At(1).S), Q.At(2).Num(), Q.At(3).Num(), Q.At(4).Num(), Q.At(5).Int(), Q.At(6).Num() });
	for (const Json& Q : M["l"].A) Out.L.push_back({ Q.At(0).Int(), Q.At(1).Num(), Q.At(2).Num(), Q.At(3).Int(), Q.At(4).Int() });
	for (const Json& Q : M["f"].A) Out.F.push_back({ Q.At(0).Int(), SkillNamed(Q.At(1).S), Q.At(2).Num(), Q.At(3).Num(), Q.At(4).Int(), Q.At(5).Num(), Q.At(6).Num(), Q.At(7).Num(), Q.At(8).Num() });
	for (const Json& Q : M["m"].A) Out.M.push_back({ Q.At(0).Int(), Q.At(2).Num(), Q.At(3).Num(), Q.At(4).Int(), Q.At(5).Num(), Q.At(6).Int() });
	for (const Json& Q : M["ev"].A) { Event E; if (ReadEvent(Q, E)) Out.Events.push_back(E); }
	Out.Me = Maybe(M["me"], ReadOwn);
	return true;
}
Opening ReadOpening(const Json& M) { return { M["you"].Int(-1), M["goal"].Int(5), M["round"].Int(1), M["was"].S, ReadRoster(M["roster"]), ReadWins(M["wins"]) }; }
Ending ReadEnding(const Json& M)
{
	Ending E{ M["winner"].Int(-1), M["goal"].Int(5), M["round"].Int(1), M["final"].Yes(), M["wait"].Num(), ReadWins(M["wins"]), {} };
	for (const Json& Q : M["stats"].A) E.Stats.push_back({ Q["kills"].Int(), static_cast<long long>(Q["dealt"].Num()), Q["alive"].Yes() });
	return E;
}
Room ReadRoom(const Json& M)
{
	Room R; R.Code = M["code"].S; R.Phase = M["phase"].S; R.Public = M["pub"].Yes(); R.Bots = M["bots"].Yes(); R.Able = M["able"].Yes(); R.Go = M["go"].Yes(); R.Wait = M["wait"].Int(-1); R.Goal = M["goal"].Int(5); R.Wins = ReadWins(M["wins"]);
	for (const Json& Q : M["members"].A) R.Members.push_back({ Q["name"].S, ClassOf(Q["cls"].S), Q["team"].Int(), Q["host"].Yes(), Q["you"].Yes(), Q["ready"].Yes() });
	return R;
}

std::string SayJoin(std::string_view Id, std::string_view Name, Cls C, std::string_view Mode, std::string_view Code)
{
	return "{\"t\":\"join\",\"id\":" + Quote(Id) + ",\"name\":" + Quote(Name) + ",\"cls\":\"" + ClsIds[static_cast<size_t>(C)] + "\",\"v\":" + std::to_string(Proto) + ",\"mode\":" + Quote(Mode) + ",\"code\":" + Quote(Code) + "}";
}
std::string SayInput(const Input& In, int Seq)
{
	char B[160];
	std::snprintf(B, sizeof B, "{\"t\":\"i\",\"s\":%d,\"ax\":%.2f,\"ay\":%.2f,\"b\":%d,\"n\":%d,\"sk\":%d,\"tg\":%d}", Seq, In.Ax, In.Ay, In.B, In.N, In.Sk, In.Tg);
	return B;
}
}
