#include "LtBody.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimationPoseData.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

namespace
{
	lt::Rot Ours(const FQuat& Q) { return { Q.X, Q.Y, Q.Z, Q.W }; }
	FQuat Theirs(const lt::Rot& Q) { return FQuat(Q.X, Q.Y, Q.Z, Q.W); }
	lt::V3 Ours(const FVector& P) { return { P.X, P.Y, P.Z }; }
	FVector Theirs(const lt::V3& P) { return FVector(P.X, P.Y, P.Z); }
	const FName NRun("run");
	constexpr double Peek = 1 / 120.; // how far ahead a new movement is looked at to learn its speed
	constexpr int32 Strides = 16;
}
double ULtBody::Long() const { return Clip ? Clip->GetPlayLength() : 1.0; }

void ULtBody::Play(FName Name, float Speed, float Blend, bool bLoop)
{
	const TObjectPtr<UAnimSequence>* Found = Clips.Find(Name);
	if (!Found || !*Found) return;
	Clip = *Found; Playing = Name; At = 0; Rate = Speed; bLooping = bLoop; Over = nullptr; Above = NAME_None; bJoin = Name == NRun; Ask(Blend);
}
void ULtBody::Free(FName Under, float Speed, float Blend)
{
	const TObjectPtr<UAnimSequence>* Found = Clips.Find(Under);
	if (!Found || !*Found || !Clip) return;
	if (!Over && !bLooping) { Over = Clip; Above = Playing; OverAt = At; OverRate = Rate; }
	Clip = *Found; Playing = Under; At = 0; Rate = Speed; bLooping = true; bJoin = Under == NRun; Ask(Blend);
}
void ULtBody::Flinch(FName Name, float Secs, float Blend)
{
	const TObjectPtr<UAnimSequence>* Found = Clips.Find(Name);
	if (!Found || !*Found) return;
	Over = *Found; Above = Name; OverAt = 0; OverRate = Secs > 0 ? Over->GetPlayLength() / Secs : 1; Ask(Blend);
}
void ULtBody::Advance(float Dt)
{
	if (!Clip) return;
	At += double(Dt) * Rate; const double L = Long();
	At = bLooping ? FMath::Fmod(At, L) : FMath::Min(At, L);
	if (Over) { OverAt += double(Dt) * OverRate; if (OverAt >= Over->GetPlayLength() - .04) { Over = nullptr; Above = NAME_None; Ask(.30f); } } // the arms fall in with the legs again
}

void FLtBodyProxy::PreUpdate(UAnimInstance* In, float Dt)
{
	FAnimInstanceProxy::PreUpdate(In, Dt);
	ULtBody* B = CastChecked<ULtBody>(In);
	Clip = B->Clip; Whole.At = B->At; Whole.Rate = B->Rate; Whole.bLoop = B->bLooping; Over = B->Over; Upper.At = B->OverAt; Upper.Rate = B->OverRate; Step += Dt; bSwings = B->bSwings; Twist = B->Twist;
	if (B->MeltAsk >= 0) { Carry.Start(B->MeltAsk); B->MeltAsk = -1; }
	if (B->bJoin) { bJoin = true; B->bJoin = false; } else if (B->Playing != NRun) { bJoin = false; Whole.Phase = 0; }
	if (B->bAfresh) { bAfresh = true; B->bAfresh = false; }
}

bool FLtBodyProxy::Evaluate(FPoseContext& Out)
{
	if (!Clip) { Out.ResetToRefPose(); return true; }
	if (Known != Out.Pose.GetBoneContainer().GetCompactPoseNumBones()) { Out.ResetToRefPose(); Learn(Out.Pose); }
	const float Dt = FMath::Min(Step, .1f); Step = 0;
	Melt(Out, Dt);
	if (bSwings) Swing(Out.Pose, Dt);
	return true;
}

// Bones named like cape3_0, cape3_1 and so on hang from one another: a strand. Everything else is flesh.
void FLtBodyProxy::Learn(const FCompactPose& Pose)
{
	const FBoneContainer& Bones = Pose.GetBoneContainer(); const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
	Known = Bones.GetCompactPoseNumBones(); Flesh.Reset(); Strands.Reset(); bAfresh = true; Above.Reset(); Low.Init(false, Known); Loose.Init(1, Known); Chest = -1; Stride.Reset(); StrideOf = nullptr; WholeReel = FReel(); UpperReel = FReel();
	TMap<FString, int32> Which; for (int32& L : Legs) L = -1;
	static const TCHAR* LegNames[6] = { TEXT("L_Thigh"), TEXT("L_Calf"), TEXT("L_Foot"), TEXT("R_Thigh"), TEXT("R_Calf"), TEXT("R_Foot") };
	struct FKind { const TCHAR* Name; float Stiff; };
	static const FKind Kinds[] = { { TEXT("skirt"), 2.2f }, { TEXT("over"), 2.f }, { TEXT("sash"), 1.4f }, { TEXT("cape"), 1.3f }, { TEXT("hairs"), 1.8f }, { TEXT("hair"), 1.6f }, { TEXT("rag"), .5f }, { TEXT("hang"), .5f } };
	for (int32 I = 0; I < Known; I++)
	{
		const FString Name = Ref.GetBoneName(Bones.MakeMeshPoseIndex(FCompactPoseBoneIndex(I)).GetInt()).ToString();
		for (int32 L = 0; L < 6; L++) if (Name == LegNames[L]) Legs[L] = I;
		int32 Bar = INDEX_NONE; const FKind* Kind = nullptr;
		if (Name.FindLastChar('_', Bar) && Name.Mid(Bar + 1).IsNumeric()) for (const FKind& K : Kinds) if (Name.StartsWith(K.Name)) { Kind = &K; break; }
		if (!Kind)
		{
			const FCompactPoseBoneIndex Up = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(I)); const int32 P = Up.IsValid() ? Up.GetInt() : -1; if (Name == TEXT("Spine1")) Chest = I;
			if (I == Chest || (P >= 0 && Above.Contains(P))) { Above.Add(I); Loose[I] = I == Chest ? 1 : FMath::Max(.85f, Loose[P] - .03f); } else Low[I] = true; // a hand arrives a little after its shoulder
			Flesh.Add(I); continue;
		}
		const FString Root = Name.Left(Bar); const int32* Have = Which.Find(Root);
		if (!Have)
		{
			FStrand S; S.Stiff = Kind->Stiff; const FString K = Kind->Name;
			S.Pull = K == TEXT("hang") ? .6f : .22f; S.bLegs = K != TEXT("rag") && K != TEXT("hang") && K != TEXT("hair") && K != TEXT("hairs");
			Have = &Which.Add(Root, Strands.Add(S));
		}
		Strands[*Have].Bones.Add(I);
	}
	int32 N = 0; for (FStrand& S : Strands) { S.First = N; N += S.Bones.Num(); }
	Now.SetNumZeroed(N); Was.SetNumZeroed(N);
	Carry.Reset(size_t(Known));
}

// ---- Where the movements want every bone ----
void FLtBodyProxy::Load(const UAnimSequence* Of, int32 Key, bool bLoop, FPoseContext& Like, TArray<FTransform>& Into) const
{
	const double L = Of->GetPlayLength(); const int32 Last = FMath::Max(1, FMath::RoundToInt32(L * lt::kPoses)); Key = bLoop ? (Key % Last + Last) % Last : FMath::Clamp(Key, 0, Last);
	FPoseContext One(Like); FAnimationPoseData Data(One); Of->GetAnimationPose(Data, FAnimExtractContext(FMath::Min(Key / lt::kPoses, L), false));
	Into.SetNumUninitialized(Known); for (int32 I = 0; I < Known; I++) Into[I] = One.Pose[FCompactPoseBoneIndex(I)];
}
void FLtBodyProxy::Take(FReel& Reel, const UAnimSequence* Of, const FPart& P, double Ahead, FPoseContext& Like, TArray<FTransform>& Into)
{
	const double L = Of->GetPlayLength(); double T = P.At + P.Phase + Ahead * P.Rate; T = P.bLoop ? FMath::Fmod(T, L) : FMath::Clamp(T, 0., L);
	const int32 Last = FMath::Max(1, FMath::RoundToInt32(L * lt::kPoses)); const double F = FMath::Min(T * lt::kPoses, double(Last)); const int32 I = FMath::Clamp(FMath::FloorToInt32(F), 0, Last - 1);
	if (Reel.Of != Of || I != Reel.I) // most often the next one: three of the four are here already
	{
		const bool bNext = Reel.Of == Of && I == Reel.I + 1; if (bNext) { Swap(Reel.K[0], Reel.K[1]); Swap(Reel.K[1], Reel.K[2]); Swap(Reel.K[2], Reel.K[3]); }
		for (int32 K = bNext ? 3 : 0; K < 4; K++) Load(Of, I - 1 + K, P.bLoop, Like, Reel.K[K]); Reel.Of = Of; Reel.I = I;
	}
	double W[4]; lt::Weights(F - I, W); Into = Reel.K[1];
	for (const int32 B : Flesh) { const FTransform &A = Reel.K[0][B], &C = Reel.K[1][B], &D = Reel.K[2][B], &E = Reel.K[3][B]; Into[B].SetRotation(Theirs(lt::Flow(Ours(A.GetRotation()), Ours(C.GetRotation()), Ours(D.GetRotation()), Ours(E.GetRotation()), W))); Into[B].SetTranslation(Theirs(lt::Flow(Ours(A.GetTranslation()), Ours(C.GetTranslation()), Ours(D.GetTranslation()), Ours(E.GetTranslation()), W))); }
}
void FLtBodyProxy::Aim(double Ahead, FPoseContext& Like, TArray<FTransform>& Into)
{
	Take(WholeReel, Clip, Whole, Ahead, Like, Into); if (Chest < 0) return;
	const FBoneContainer& Bones = Like.Pose.GetBoneContainer(); const auto Facing = [&](const TArray<FTransform>& P) { FQuat Q = FQuat::Identity; for (FCompactPoseBoneIndex U = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(Chest)); U.IsValid(); U = Bones.GetParentBoneIndex(U)) Q = P[U.GetInt()].GetRotation() * Q; return Q; };
	const FQuat Belt = Facing(Into); FQuat Breast = Belt * Into[Chest].GetRotation();
	if (Over) // the chest keeps facing as it was drawn, whatever the hips do under it
	{
		Take(UpperReel, Over, Upper, Ahead, Like, Mix3); Breast = Facing(Mix3) * Mix3[Chest].GetRotation(); for (const int32 B : Above) Into[B] = Mix3[B];
	}
	Into[Chest].SetRotation((Belt.Inverse() * (FQuat(FVector::UpVector, Twist) * Breast)).GetNormalized());
}
// Where in its stride a run should start: where the legs are nearest to how they stand now.
void FLtBodyProxy::Join(FPoseContext& Like)
{
	bJoin = false; Whole.Phase = 0; if (!Carry.Known()) return; const double L = Clip->GetPlayLength();
	if (StrideOf != Clip.Get()) { StrideOf = Clip.Get(); Stride.SetNum(Strides); TArray<FTransform> P; for (int32 K = 0; K < Strides; K++) { Load(Clip, FMath::RoundToInt32(K * L * lt::kPoses / Strides), true, Like, P); Stride[K].SetNum(Known); for (int32 B = 0; B < Known; B++) Stride[K][B] = P[B].GetRotation(); } }
	double Best = 1e9; for (int32 K = 0; K < Strides; K++) { double D = 0; for (const int32 B : Flesh) if (Low[B]) D += lt::Len(lt::Log(Carry.Seen(size_t(B)) * lt::Back(Ours(Stride[K][B])))); if (D < Best) { Best = D; Whole.Phase = FMath::RoundToInt32(K * L * lt::kPoses / Strides) / lt::kPoses; } }
}
void FLtBodyProxy::Melt(FPoseContext& Out, float Dt)
{
	if (bJoin) Join(Out);
	const bool bNew = Carry.Fresh() && Dt > 0; if (bNew) Aim(Peek, Out, Soon3); Aim(0, Out, Now3);
	for (int32 I = 0; I < Known; I++) Out.Pose[FCompactPoseBoneIndex(I)] = Now3[I];
	for (const int32 B : Flesh)
	{
		FTransform& T = Out.Pose[FCompactPoseBoneIndex(B)]; const FTransform& A = bNew ? Soon3[B] : Now3[B]; lt::Rot Q = Ours(T.GetRotation()); lt::V3 P = Ours(T.GetTranslation());
		Carry.Pose(size_t(B), Q, P, Ours(A.GetRotation()), Ours(A.GetTranslation()), Peek, Dt, Loose[B]); T.SetRotation(Theirs(Q).GetNormalized()); T.SetTranslation(Theirs(P));
	}
	Carry.Done(Dt);
}

void FLtBodyProxy::Swing(FCompactPose& Pose, float Dt)
{
	if (Strands.IsEmpty()) return;
	const FBoneContainer& Bones = Pose.GetBoneContainer(); const FTransform World = GetComponentTransform(); const double Size = World.GetScale3D().X;
	TArray<FTransform, TInlineAllocator<300>> At3; At3.SetNum(Known); // every bone in the world, as posed
	for (int32 I = 0; I < Known; I++)
	{
		const FCompactPoseBoneIndex C(I); const FCompactPoseBoneIndex P = Bones.GetParentBoneIndex(C);
		At3[I] = Pose[C] * (P.IsValid() ? At3[P.GetInt()] : World);
	}
	const int32 Steps = FMath::Clamp(FMath::CeilToInt32(Dt * 60 - .01f), 1, 6); const float H = FMath::Max(Dt / Steps, .0005f), R = H * 60;
	const float Keep = FMath::Pow(.55f, R);
	const double ThighR = .085 * 100 * Size, CalfR = .065 * 100 * Size, LinkR = .03 * 100 * Size;
	for (const FStrand& S : Strands)
	{
		const int32 N = S.Bones.Num(); if (N < 2) continue;
		const FCompactPoseBoneIndex RootOf = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(S.Bones[0]));
		const FTransform Hook = RootOf.IsValid() ? At3[RootOf.GetInt()] : World;
		if (bAfresh) for (int32 J = 0; J + 1 < N; J++) Now[S.First + J] = Was[S.First + J] = At3[S.Bones[J + 1]].GetLocation();
		for (int32 T = 0; T < (Dt > 0 ? Steps : 1); T++)
		{
			FTransform Up = Hook;
			for (int32 J = 0; J < N; J++)
			{
				FTransform& L = Pose[FCompactPoseBoneIndex(S.Bones[J])]; FTransform Me = At3[S.Bones[J]];
				// From here on the bone keeps its drawn turn against its parent, and is then bent to where its end has swung.
				const FTransform Drawn = Me.GetRelativeTransform(J ? At3[S.Bones[J - 1]] : Hook); FTransform Mine = Drawn * Up;
				if (J + 1 < N)
				{
					const FVector Head = Mine.GetLocation(); const FVector Rest = Mine.TransformPosition(At3[S.Bones[J + 1]].GetRelativeTransform(Me).GetLocation()) - Head;
					const double Len = Rest.Size(); if (Len < .01) { Up = Mine; continue; }
					FVector& Tip = Now[S.First + J]; FVector& Old = Was[S.First + J]; FVector Next = Tip;
					if (Dt > 0)
					{
						Next = Tip + (Tip - Old) * (Keep * (T ? 1.f : R / FMath::Max(.05f, LastStep))) + Rest / Len * (S.Stiff * 100 / 60 * R * R) - FVector(0, 0, S.Pull * 100 / 60 * R * R);
						Next = Head + (Next - Head).GetSafeNormal() * Len;
						if (S.bLegs) for (int32 Q = 0; Q < 6; Q += 3) for (int32 E = 0; E < 2; E++) if (Legs[Q + E] >= 0 && Legs[Q + E + 1] >= 0)
						{
							const FVector A = At3[Legs[Q + E]].GetLocation(), B = At3[Legs[Q + E + 1]].GetLocation(), C = FMath::ClosestPointOnSegment(Next, A, B);
							const double Clear = (E ? CalfR : ThighR) + LinkR; const FVector Off = Next - C; const double D = Off.Size();
							if (D < Clear && D > .001) Next = Head + (C + Off / D * Clear - Head).GetSafeNormal() * Len;
						}
						if (Next.Z < 3) { Next.Z = 3; Next = Head + (Next - Head).GetSafeNormal() * Len; }
						Old = Tip; Tip = Next;
					}
					Mine.SetRotation((FQuat::FindBetweenNormals(Rest / Len, (Next - Head).GetSafeNormal()) * Mine.GetRotation()).GetNormalized());
				}
				if (T == Steps - 1 || Dt <= 0) L.SetRotation((Up.GetRotation().Inverse() * Mine.GetRotation()).GetNormalized());
				Up = Mine;
			}
		}
	}
	bAfresh = false; if (Dt > 0) LastStep = R;
}
