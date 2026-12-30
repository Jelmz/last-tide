// The fighters' real bodies, moved by the game's own LtFighter and LtBody, 144 times a second, through the moments a fight is made of.
// See make.py. Says how suddenly the hands, feet, head and blade change their speed, and whether the blade is where it was drawn when the blow lands.
#include "Stage.h"
#include <map>
#define private public
#define protected public
#include "Game/LtFighter.h"
#include "Game/LtBody.h"
#undef private
#undef protected
using namespace lt;
struct Folk { FBoneContainer Bones; std::map<std::string, UAnimSequence> Clips; }; static std::map<std::string, Folk> All;
template<> USkeletalMesh* LoadObject(void*, const char* P, void*, int) { return new USkeletalMesh{ P }; } template<> UStaticMesh* LoadObject(void*, const char*, void*, int) { return nullptr; } template<> UMaterialInterface* LoadObject(void*, const char*, void*, int) { return nullptr; }
template<> UAnimSequence* LoadObject(void*, const char* P, void*, int) { const std::string S = P; const size_t A = S.rfind('.') + 1; const std::string W = S.substr(13, S.find('/', 13) - 13), C = S.substr(A + W.size()); Folk& F = All[W]; return F.Clips.count(C) ? &F.Clips[C] : nullptr; }
static void Read(const char* File)
{
	std::ifstream In(File, std::ios::binary); const auto Get = [&](auto& X) { In.read(reinterpret_cast<char*>(&X), sizeof X); };
	for (int W = 0; W < 4; ++W)
	{
		char N[9] = {}, B[17] = {}; int Bn, Cn; In.read(N, 8); Get(Bn); Get(Cn); Folk& F = All[N]; for (int I = 0; I < Bn; ++I) { int U; In.read(B, 16); Get(U); F.Bones.Ref.N.push_back(B); F.Bones.Up.push_back(U); }
		for (int I = 0; I < Cn; ++I) { char C[9] = {}; In.read(C, 8); UAnimSequence& A = F.Clips[C]; Get(A.L); Get(A.N); for (int K = 0; K < A.N * Bn; ++K) { float V[7]; Get(V); FTransform T; T.Q = FQuat(-V[0], -V[2], -V[1], V[3]); T.P = FVector(V[4], V[6], V[5]) * 100; A.K.push_back(T); } } // to Unreal's axes
	}
}
constexpr double Fr = 1 / 144.;
struct Stage
{
	ALtFighter F; ViewUnit U; Folk& W; FPoseContext Pose; std::vector<int32> Watch; std::vector<FVector> P1, P2; int N = 0; double Sum = 0, Worst = 0, T = 0, Wt = 0; std::string Wb; int Count = 0; std::vector<FVector> Now;
	explicit Stage(Cls C) : W(All[ClsIds[int(C)]]) { srand(1); F.Setup(C, 0, false); U = ViewUnit(); U.X = U.Y = 0; U.Hp = U.Max = 1000; U.Flags = Alive; U.Face = 0; Pose.Pose.C = &W.Bones; Pose.Pose.B.resize(W.Bones.Up.size()); for (size_t I = 0; I < W.Bones.Ref.N.size(); ++I) for (const char* B : { "Head", "L_Hand", "R_Hand", "L_Foot", "R_Foot", "L_Forearm", "R_Forearm", "L_Calf", "R_Calf", "weapon" }) if (W.Bones.Ref.N[I] == B) Watch.push_back(int32(I)); }
	void Run(double Secs, double Speed, bool bCount = true) // moves on, the way he faces
	{
		for (double E = T + Secs - 1e-9; T < E; T += Fr)
		{
			U.X += std::cos(Way) * Speed * Fr; U.Y += std::sin(Way) * Speed * Fr; F.Show(U, float(Fr)); USkeletalMeshComponent* M = F.Body; UAnimInstance* A = M->GetAnimInstance(); FTransform Root; Root.Q = F.Rotn; Root.P = F.Loc; FTransform Me; Me.Q = M->Q; Me.P = M->P; Me.S = M->S; Me = Me * Root; A->Proxy->World = Me; A->Proxy->PreUpdate(A, float(Fr)); A->Proxy->Evaluate(Pose);
			std::vector<FTransform> G(Pose.Pose.B.size()); for (size_t I = 0; I < G.size(); ++I) G[I] = Pose.Pose.B[I] * (W.Bones.Up[I] >= 0 ? G[size_t(W.Bones.Up[I])] : Me); Now.clear(); for (const int32 I : Watch) Now.push_back((W.Bones.Ref.N[size_t(I)] == "weapon" ? G[size_t(I)].TransformPosition(FVector(0, 0, 200)) : G[size_t(I)].P) * .01 - FVector(U.X, U.Y, 0));
			if (++N > 3 && bCount && F.Gone < .5) for (size_t I = 0; I < Now.size(); ++I) { if (W.Bones.Ref.N[size_t(Watch[I])] == "weapon") continue; const double D = ((Now[I] - P1[I]) - (P1[I] - P2[I])).Size() / Fr; Sum += D * D; ++Count; if (D > Worst) { Worst = D; Wt = T; Wb = W.Bones.Ref.N[size_t(Watch[I])]; } }
			P2 = N > 1 ? P1 : Now; P1 = Now; for (const FVector& V : Now) if (!(std::fabs(V.X) + std::fabs(V.Y) + std::fabs(V.Z) < 20)) { std::printf("A BONE IS LOST at %.3f\n", T); std::exit(1); }
		}
	}
	double Way = 0; void Turn(double A) { Way = U.Face = A; }
	void Do(Skill K, double Busyness, double Speed = 0) { F.CastSkill(K); U.Flags |= Busy; Run(Busyness, 0); U.Flags &= ~Busy; if (Speed > 0) Run(.5, Speed); }
};
int main(int, char** V)
{
	Read(V[1]); std::map<std::string, Skill> By; for (int I = 0; I < int(std::size(SkillIds)); ++I) By[SkillIds[I]] = Skill(I); const Skill Mine[4] = { By["slice"], By["lamp"], By["spout"], By["tusk"] }, Next[4] = { By["slice"], By["storm"], By["spout"], By["wave"] };
	const auto Say = [](const char* W, Stage& S) { std::printf("%-7s %-34s %6.2f %8.1f   at %.2f s, %s\n", ClsIds[int(S.F.Kind)], W, std::sqrt(S.Sum / S.Count), S.Worst, S.Wt, S.Wb.c_str()); };
	std::printf("%-42s %6s %8s\n", "changes of speed, m/s, frame to frame", "usual", "worst");
	for (int C = 0; C < 4; ++C)
	{
		const Cls K = Cls(C); const double T = C == 0 ? .36 : C == 3 ? .48 : .52;
		{ Stage S(K); S.Run(.5, 0); S.Run(.7, 11); S.Run(.6, 0); Say("stand, run, stand", S); }
		{ Stage S(K); S.Run(.6, 11); S.Do(Mine[C], T, 11); S.Do(Mine[C], T, 11); Say("run, skill, run, skill, run", S); }
		{ Stage S(K); S.Run(.4, 0); S.Do(Mine[C], T); S.Do(Next[C], T); S.Do(Mine[C], T); S.Run(.7, 0); Say("skill after skill, then stand", S); }
		{ Stage S(K); S.Run(.5, 11); for (int I = 1; I < 6; ++I) { S.Turn(I % 2 ? 2.2 : 0); S.Run(.35, 11); } Say("turning hard while running", S); }
		{ Stage S(K); S.Run(.5, 11); for (int I = 0; I < 4; ++I) { S.F.Hit(120, S.F.GetActorLocation() + FVector(200, 50, 0)); S.Run(.22, 11); } Say("hit again and again while running", S); }
		{ Stage S(K); S.Run(.5, 11); for (int I = 0; I < 4; ++I) { S.F.CastSkill(By["tele"]); S.U.Flags |= Busy; S.Run(.1, 0); S.U.X += 9; S.U.Face += 2; S.F.Jumped(); S.Run(.38, 0); S.U.Flags &= ~Busy; } S.Run(.4, 11); Say("four teleports, then running", S); }
		if (C == 0) { Stage S(K); S.Run(.4, 0); S.U.Flags |= Spinning; S.Run(.7, 5); S.U.Flags &= ~Spinning; S.Run(.5, 11); Say("spin, then run", S); }
		if (C == 0) { Stage S(K); S.Run(.4, 11); S.F.CastSkill(Skill::Vault); S.U.Flags |= Vaulting; S.U.VaultH = 3; for (int I = 0; I < 100; ++I) { S.U.VaultT = I / 100.; S.Run(Fr, 9); } S.U.Flags &= ~Vaulting; S.Run(.7, 11); Say("run, vault, run", S); }
	}
	// The blow lands a fifth of a second into the swing: where is the blade, against the swing as it was drawn?
	std::vector<FVector> Drawn; int Bad = 0;
	for (int How = 0; How < 14; ++How)
	{
		Stage S(Cls::Mill); const char* W[14] = { "standing", "standing a while", "running", "another swing", "spinning", "spinning", "spinning", "spinning", "spinning", "spinning", "spinning", "spinning", "spinning", "spinning" }; if (How == 1) S.Run(.7, 0); if (How == 2) S.Run(.6, 11); if (How == 3) S.Do(Skill::Slice, .36); if (How > 3) { S.U.Flags |= Spinning; S.Run(.4 + .016 * How, 5); S.U.Flags &= ~Spinning; }
		if (!How) { S.F.Act("slice", 0, 0); S.F.Acting = .6; } else S.F.CastSkill(Skill::Slice); S.U.Flags |= Busy; S.Run(.2, 0); const FVector B = S.Now.back(); if (!How) Drawn = { B }; const double D = (B - Drawn[0]).Size() * 100; std::printf("blade as the blow lands, after %-18s %4.0f cm off\n", W[How], D); Bad += D > 45;
	}
	std::printf("poses read off the drawings: %d\nbodies: %s\n", UAnimSequence::Reads, Bad ? "WRONG" : "OK"); return Bad || !UAnimSequence::Reads;
}
