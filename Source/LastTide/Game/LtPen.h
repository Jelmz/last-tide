// What every screen is drawn with. Places are in a picture 1080 high, whatever size the real one is.
#pragma once
#include "CoreMinimal.h"
#include "Rendering/DrawElements.h"
#include "Rendering/RenderingCommon.h"
#include "Styling/SlateBrush.h"

class UTexture2D;
enum class ELtFace : uint8 { Title, Body, Bold };

namespace LtInk
{
	inline FLinearColor Hex(uint32 C, double A = 1) { FLinearColor L(FColor(C >> 16 & 255, C >> 8 & 255, C & 255)); L.A = float(A); return L; }
	inline FLinearColor Fade(FLinearColor C, double A) { C.A *= float(A); return C; }
	inline const FLinearColor Bone = Hex(0xfff3df), Dim = Hex(0xb9ae98), Panel = Hex(0x070914, .93), Line = Hex(0x5e4a30), Ally = Hex(0x4fa8ff), Foe = Hex(0xff5a42), Brass = Hex(0xd6a85c), Gold = Hex(0xffd27a), Blood = Hex(0xb01c30), Picked = Hex(0x4a2416), Ink = Hex(0x05060d);
	inline const FLinearColor Mine = Hex(0xf2b23c), AllyName = Hex(0xbfe2ff), FoeName = Hex(0xffb3a4), MyName = Hex(0xffe39a);
}

struct FLtPen
{
	const FGeometry& Geo; FSlateWindowElementList& Out; int32 Layer; double Scale, Wide; FSlateResourceHandle White;
	double A = 1; // everything drawn is this solid
	FVector2D Off = FVector2D::ZeroVector; // and moved by this much
	double Z = 1; FVector2D Pin = FVector2D::ZeroVector; // then drawn this much larger, growing out of this place
	void Zoom(double K = 1, FVector2D At = FVector2D::ZeroVector) { Z = K; Pin = At; }
	FVector2D Real(const FVector2D& P) const { return ((P + Off - Pin) * Z + Pin) * Scale; } // where that is on the real screen

	void Fan(const TArray<FVector2D>& P, const FLinearColor& C);
	void Rect(double X, double Y, double W, double H, const FLinearColor& C) { Fan({ { X, Y }, { X + W, Y }, { X + W, Y + H }, { X, Y + H } }, C); }
	void Edge(double X, double Y, double W, double H, const FLinearColor& C, double T);
	void Lean(double X, double Y, double W, double H, const FLinearColor& C, double K = .32);
	void Disc(FVector2D M, double R, const FLinearColor& C, double Sq = 1);
	void Arc(FVector2D M, double R, const FLinearColor& C, double T, double Sq);
	void Stud(FVector2D M, double R, const FLinearColor& C) { Fan({ { M.X - R, M.Y }, { M.X, M.Y - R }, { M.X + R, M.Y }, { M.X, M.Y + R } }, C); }
	void Path(TArray<FVector2D> P, const FLinearColor& C, double T, bool bClosed = false);
	void Shade(double X, double Y, double W, double H, const FLinearColor& From, const FLinearColor& To);
	void Fall(double Y, double H, const FLinearColor& From, const FLinearColor& To); // right across the screen, from the top down
	void Gem(FVector2D M, double R, const FLinearColor& C); // a small cut stone in a gold setting
	void Ringed(const TArray<FVector2D>& P, const FLinearColor& C, double T, double Glow = 0); // a gold line on an ink one, alight if asked
	void Strip(double X, double Step, const TArray<double>& Top, const TArray<double>& Foot, const FLinearColor& C); // between two lines that run along together
	void Bar(double X, double Y, double W, double H, double K, const FLinearColor& C, double Trail = 0);
	void Text(ELtFace F, FVector2D P, const FString& T, double Size, FLinearColor C, int32 Align = 0, double Border = 5, FLinearColor Ring = FLinearColor(0, 0, 0, .85f));
	void Icon(const FString& Id, double X, double Y, double Size, const FLinearColor& C);
	void Picture(const FString& Id, const TArray<FVector2D>& P, FVector2D Middle, double Across, const FLinearColor& C, double Down = 0); // cut to any shape
	void Flow(const FString& Id, FVector2D At, FVector2D Size, double Step, const TArray<double>& Top, const TArray<double>& Foot, const FLinearColor& C); // the part of a picture that lies between two lines running across it
	void Stroke(const FString& Id, double X, double Y, double W, double H, const FLinearColor& C) { Picture(Id, { { X, Y }, { X + W, Y }, { X + W, Y + H }, { X, Y + H } }, { X + W / 2, Y + H / 2 }, W, C, H); } // a brush stroke, stretched to fit
	void Clip(double X, double Y, double W, double H); void Unclip();

	static void Begin(const TMap<FString, TObjectPtr<UTexture2D>>* Icons); static void End();
	static double Long(ELtFace F, const FString& T, double Size);
	static TArray<FString> Wrap(ELtFace F, const FString& T, double Size, double W);

private:
	static TSharedPtr<FSlateBrush> Brush(const FString& Id);
};
