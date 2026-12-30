// How one movement becomes the next. Nothing is ever faded over: the moment a new movement begins, every bone remembers how far it is from
// where that movement wants it and how fast it was going, and lets both run out, like a limb that has weight. So neither the place nor the
// speed of a hand ever jumps. No Unreal types, so Tools/moves.cpp can measure it on any computer.
#pragma once
#include <algorithm>
#include <cmath>
#include <vector>

namespace lt
{
struct V3 { double X = 0, Y = 0, Z = 0; };
inline V3 operator+(V3 A, V3 B) { return { A.X + B.X, A.Y + B.Y, A.Z + B.Z }; }
inline V3 operator-(V3 A, V3 B) { return { A.X - B.X, A.Y - B.Y, A.Z - B.Z }; }
inline V3 operator*(V3 A, double K) { return { A.X * K, A.Y * K, A.Z * K }; }
inline double Len(V3 A) { return std::sqrt(A.X * A.X + A.Y * A.Y + A.Z * A.Z); }

struct Rot { double X = 0, Y = 0, Z = 0, W = 1; };
inline Rot operator*(const Rot& A, const Rot& B) // first B, then A, as Unreal has it
{
	return { A.W * B.X + A.X * B.W + A.Y * B.Z - A.Z * B.Y, A.W * B.Y - A.X * B.Z + A.Y * B.W + A.Z * B.X, A.W * B.Z + A.X * B.Y - A.Y * B.X + A.Z * B.W, A.W * B.W - A.X * B.X - A.Y * B.Y - A.Z * B.Z };
}
inline Rot Back(const Rot& Q) { return { -Q.X, -Q.Y, -Q.Z, Q.W }; }
inline V3 Turned(const Rot& Q, V3 V) { const Rot R = Q * Rot{ V.X, V.Y, V.Z, 0 } * Back(Q); return { R.X, R.Y, R.Z }; }
inline V3 Log(Rot Q) // a turn as its axis times its angle, always the short way round
{
	if (Q.W < 0) Q = { -Q.X, -Q.Y, -Q.Z, -Q.W };
	const double S = std::sqrt(Q.X * Q.X + Q.Y * Q.Y + Q.Z * Q.Z), K = S < 1e-9 ? 2 : 2 * std::atan2(S, Q.W) / S; return { Q.X * K, Q.Y * K, Q.Z * K };
}
inline Rot Exp(V3 V) { const double A = Len(V), K = A < 1e-9 ? 0.5 : std::sin(A / 2) / A; return { V.X * K, V.Y * K, V.Z * K, std::cos(A / 2) }; }
// The movements are drawn thirty poses a second. A straight line from pose to pose has a kink at each of them, which shows as a fine shiver on
// a fast screen; this is a curve through all four, so a limb never changes its speed at once. K: how far from B to C.
inline constexpr double kPoses = 30;
inline void Weights(double K, double (&W)[4]) { const double Q = K * K, C = Q * K; W[0] = (-C + 2 * Q - K) / 2; W[1] = (3 * C - 5 * Q + 2) / 2; W[2] = (-3 * C + 4 * Q + K) / 2; W[3] = (C - Q) / 2; }
inline Rot Flow(const Rot& A, const Rot& B, const Rot& C, const Rot& D, const double (&W)[4])
{
	Rot S{ 0, 0, 0, 0 }; const Rot* All[4] = { &A, &B, &C, &D };
	for (int I = 0; I < 4; ++I) { const Rot& Q = *All[I]; const double G = Q.X * B.X + Q.Y * B.Y + Q.Z * B.Z + Q.W * B.W < 0 ? -W[I] : W[I]; S.X += Q.X * G; S.Y += Q.Y * G; S.Z += Q.Z * G; S.W += Q.W * G; }
	const double N = std::sqrt(S.X * S.X + S.Y * S.Y + S.Z * S.Z + S.W * S.W); return { S.X / N, S.Y / N, S.Z / N, S.W / N };
}
inline V3 Flow(V3 A, V3 B, V3 C, V3 D, const double (&W)[4]) { return A * W[0] + B * W[1] + C * W[2] + D * W[3]; }
inline V3 Under(V3 V, double Most) { const double L = Len(V); return L > Most ? V * (Most / L) : V; }

class Melter
{
public:
	void Reset(size_t Bones) { All.assign(Bones, Bone()); bKnown = bNew = false; Last = 0; }
	void Start(double Blend) { bNew = true; Rate = Blend > 0 ? 4.6 / Blend : 0; } // Blend: after this many seconds a hundredth part is left to tell. 0: at once
	bool Fresh() const { return bNew && bKnown && Rate > 0; } // the next poses need to say where they are going as well
	Rot Seen(size_t I) const { return All[I].Q; }
	bool Known() const { return bKnown; }

	// Q and P: where the movement wants the bone now; comes back as where it is shown. Qa and Pa: where it wants it H seconds later.
	// Loose: 1 for the hips; less for what hangs from them, so that hands arrive a little after the shoulders do.
	void Pose(size_t I, Rot& Q, V3& P, const Rot& Qa, V3 Pa, double H, double Dt, double Loose = 1)
	{
		Bone& B = All[I];
		if (!bKnown || (bNew && Rate <= 0)) { B = Bone(); B.Q = B.Q2 = Q; B.P = B.P2 = P; return; }
		if (Dt <= 0) { Q = B.Q; P = B.P; return; }
		if (bNew)
		{
			// How far off the last two poses shown were from where this movement would have had the bone then: the gap, and how fast it was closing.
			const V3 To = Under(Log(Qa * Back(Q)) * (1 / H), 40), ToP = (Pa - P) * (1 / H); const double Ago = Dt + Last;
			B.R = Log(B.Q * Back(Exp(To * -Dt) * Q)); V3 Was = Log(B.Q2 * Back(Exp(To * -Ago) * Q)); if (Len(Was - B.R) > 3.1416) Was = Was * (1 - 6.2832 / Len(Was)); // the same turn the other way round
			B.Rv = Last > 0 ? Under((B.R - Was) * (1 / Last), 60) : V3(); B.O = B.P - (P - ToP * Dt); B.Ov = Last > 0 ? (B.P - B.P2) * (1 / Last) - ToP : V3();
		}
		const double W = Rate * Loose, E = std::exp(-W * Dt);
		const auto Out = [&](V3& X, V3& V) { const V3 C = V + X * W; V = (V - C * (W * Dt)) * E; X = (X + C * Dt) * E; };
		Out(B.R, B.Rv); Out(B.O, B.Ov); Q = Exp(B.R) * Q; P = P + B.O; B.Q2 = B.Q; B.P2 = B.P; B.Q = Q; B.P = P;
	}
	void Done(double Dt) { if (Dt > 0 || !bKnown) { bNew = false; Last = Dt; } bKnown = true; }

private:
	struct Bone { Rot Q, Q2; V3 P, P2, R, Rv, O, Ov; }; // shown last, shown before that, and what is left to run out with its speed
	std::vector<Bone> All; bool bKnown = false, bNew = false; double Rate = 0, Last = 0;
};

// A spring that never overshoots. X goes to nought; V is its speed.
inline void Settle(double& X, double& V, double W, double Dt) { const double E = std::exp(-W * Dt), C = V + X * W; V = (V - C * W * Dt) * E; X = (X + C * Dt) * E; }
}
