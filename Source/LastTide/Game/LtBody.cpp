#include "LtBody.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimationPoseData.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

double ULtBody::Long() const { return Clip ? Clip->GetPlayLength() : 1.0; }

void ULtBody::Play(FName Name, float Speed, float Blend, bool bLoop)
{
	const TObjectPtr<UAnimSequence>* Found = Clips.Find(Name);
	if (!Found || !*Found) return;
	Clip = *Found; Playing = Name; At = 0; Rate = Speed; bLooping = bLoop; MeltAsk = Blend;
}

void ULtBody::Advance(float Dt)
{
	if (!Clip) return;
	At += double(Dt) * Rate; const double L = Long();
	At = bLooping ? FMath::Fmod(At, L) : FMath::Min(At, L);
}

void FLtBodyProxy::PreUpdate(UAnimInstance* In, float Dt)
{
	FAnimInstanceProxy::PreUpdate(In, Dt);
	ULtBody* B = CastChecked<ULtBody>(In);
	Clip = B->Clip; At = B->At; Step += Dt; bSwings = B->bSwings;
	if (B->MeltAsk >= 0) { MeltFor = B->MeltAsk; bMeltNew = MeltFor > 0; B->MeltAsk = -1; }
	if (B->bAfresh) { bAfresh = true; B->bAfresh = false; }
}

bool FLtBodyProxy::Evaluate(FPoseContext& Out)
{
	if (!Clip) { Out.ResetToRefPose(); return true; }
	FAnimationPoseData Data(Out);
	Clip->GetAnimationPose(Data, FAnimExtractContext(At, false));
	const FBoneContainer& Bones = Out.Pose.GetBoneContainer();
	if (Known != Bones.GetCompactPoseNumBones()) Learn(Out.Pose);
	const float Dt = FMath::Min(Step, .1f); Step = 0;
	Melt(Out.Pose, Dt);
	if (bSwings) Swing(Out.Pose, Dt);
	return true;
}

// Bones named like cape3_0, cape3_1 and so on hang from one another: a strand. Everything else is flesh.
void FLtBodyProxy::Learn(const FCompactPose& Pose)
{
	const FBoneContainer& Bones = Pose.GetBoneContainer(); const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
	Known = Bones.GetCompactPoseNumBones(); Flesh.Reset(); Strands.Reset(); MeltLeft = -1; bAfresh = true;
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
		if (!Kind) { Flesh.Add(I); continue; }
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
	Turn.Init(FQuat::Identity, Flesh.Num()); TurnOff = Turn; Place.Init(FVector::ZeroVector, Flesh.Num()); PlaceOff = Place;
}

// Remember how far the new pose is from the one on screen, and let that difference melt away, so nothing ever snaps.
void FLtBodyProxy::Melt(FCompactPose& Pose, float Dt)
{
	if (bMeltNew && MeltLeft >= 0)
	{
		MeltLeft = MeltFor;
		for (int32 J = 0; J < Flesh.Num(); J++)
		{
			const FTransform& T = Pose[FCompactPoseBoneIndex(Flesh[J])]; FQuat Q = Turn[J] * T.GetRotation().Inverse(); if (Q.W < 0) Q = -Q;
			TurnOff[J] = Q; PlaceOff[J] = Place[J] - T.GetTranslation();
		}
	}
	bMeltNew = false; float W = 0;
	if (MeltLeft > 0 && MeltFor > 0) { MeltLeft = FMath::Max(0.f, MeltLeft - Dt); const float K = MeltLeft / MeltFor; W = K * K * (3 - 2 * K); }
	else MeltLeft = 0;
	for (int32 J = 0; J < Flesh.Num(); J++)
	{
		FTransform& T = Pose[FCompactPoseBoneIndex(Flesh[J])];
		if (W > 0) { T.SetRotation((FQuat::Slerp(FQuat::Identity, TurnOff[J], W) * T.GetRotation()).GetNormalized()); T.AddToTranslation(PlaceOff[J] * W); }
		Turn[J] = T.GetRotation(); Place[J] = T.GetTranslation();
	}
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
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(Dt * 60 - .01f), 1, 6); const float H = FMath::Max(Dt / Steps, .0005f), R = H * 60;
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
