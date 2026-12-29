#define private public
#include "LtHands.h"
#include "LtScreen.h"
#undef private
FILE* SVG; int Clips = 0; using namespace lt;
int main(int argc, char** argv)
{
	std::string what = argv[1]; const double W = argc > 3 ? atof(argv[3]) : 1920, H_ = argc > 4 ? atof(argv[4]) : 1080; SVG = fopen(argv[2], "w"); static ALtHands H; H.Menu = std::make_unique<FLtMenu>(H); FLtPrefs::Get().Load(); FLtPrefs::Get().Kind = Cls::Fossil;
	static TArray<UTexture2D*> T; auto pic = [&](const char* s) { UTexture2D* t = new UTexture2D{ s }; H.Icons.Add(s, t); }; for (const char* s : SkillIds) pic(s); for (const char* s : ClsIds) { pic((std::string("card_") + s).c_str()); pic((std::string("cls_") + s).c_str()); }
	FLtEye& E = H.Eye; E.Wide = W / H_ * 1080; const double FX = 0, FY = 0; FVector Dir(.4545, .4545, .766); E.P = FVector(FX * 100, FY * 100, 0) + Dir * 3780; E.F = (Dir * -1).GetSafeNormal(); E.R = FVector(.7071, -.7071, 0); E.U = FVector(-.5417, -.5417, .6428);
	Client& G = H.Game; struct S_ { const char* n; Cls c; int t; double sx, sy, hp, was; bool dead; } R[8] = { { "Castaway", Cls::Fossil, 0, -9.4, -1.4, .82, .9 }, { "Marlow", Cls::Sea, 0, -3.4, 4.3, .96, .96 }, { "Brine", Cls::Mill, 0, 4.1, 1.6, .41, .58 }, { "Tamsin", Cls::Lamp, 0, 0, 30, 0, 0, true }, { "Rusk", Cls::Mill, 1, .2, -3., .67, .8 }, { "Wick", Cls::Lamp, 1, 10.2, -2.2, .74, .74 }, { "Hollis", Cls::Sea, 1, 20, 22, 1, 1 }, { "Pike", Cls::Fossil, 1, -22, 18, .22, .22 } };
	if (argc > 5) { R[0].c = Cls(atoi(argv[5])); FLtPrefs::Get().Kind = R[0].c; }
	for (int i = 0; i < 8; i++) { typename std::decay<decltype(G.Roster[0])>::type q{}; q.Name = R[i].n; q.C = R[i].c; q.Team = R[i].t; G.Roster.push_back(q); ViewUnit u; u.X = R[i].sx * .7071 - R[i].sy / .766 * .7071; u.Y = -R[i].sx * .7071 - R[i].sy / .766 * .7071; u.Max = 1950; u.Hp = R[i].hp * 1950; u.Flags = R[i].dead ? 0 : int(Alive); u.Storm = 4; u.Cd[2] = i ? 0 : .6; G.Shown.U.push_back(u); H.Soft.Add(i, { R[i].hp, R[i].was }); }
	G.Me = 0; G.bOwn = true; G.Shown.K = 56; G.Use.Left = 1; G.Use.Right = 2; G.Locked = argc > 6 ? 4 : -1; H.Now = 100; H.Wins[0] = 2; H.Wins[1] = 1; H.Goal = 5; H.Veil = 0; H.BannerA = 0; H.Stage = ELtStage::Play; H.Mouse = { -50, -50 };
	H.Numbers.Add({ 99.8, .8, FVector(G.Shown.U[4].X * 100 - 60, G.Shown.U[4].Y * 100, 250), "350", 54, FLinearColor(FColor(0xff, 0xd0, 0x70)), -90 }); H.Numbers.Add({ 99.8, .8, FVector(G.Shown.U[2].X * 100, G.Shown.U[2].Y * 100, 250), "50", 30, FLinearColor(FColor(0x8f, 0xe8, 0xff)), 60 });
	H.Feed.Add({ 97, "Wick butchered Tamsin", FLinearColor(FColor(0xff, 0xb3, 0xa4)), 330 }); H.Feed.Add({ 98, "Castaway butchered Hollis", FLinearColor(FColor(0xff, 0xf3, 0xdf)), 354 });
	FLtMenu& M = *H.Menu; M.PageAge = 9; M.OverAge = 9; auto page = [&](FLtMenu::EOver o) { if (o != FLtMenu::EOver::None) M.Open(o); };
	if (what != "fight" && what != "room") H.Stage = ELtStage::Menu; if (what == "room") { H.bRoom = true; H.Tally.N = 14; H.Tally.Sum = 4210; H.Tally.From = 92; H.Tally.Last = 99; H.Tally.Best = 350; } if (what == "board") page(FLtMenu::EOver::Board); if (what == "settings") page(FLtMenu::EOver::Settings); if (what == "keys") { page(FLtMenu::EOver::Settings); M.Tab = 1; } if (what == "private") page(FLtMenu::EOver::Private); if (what == "pause") { H.Stage = ELtStage::Play; page(FLtMenu::EOver::Pause); }
	if (what == "result") { H.Stage = ELtStage::Play; H.Last.Final = true; H.Last.Winner = 0; for (int i = 0; i < 8; i++) { typename std::decay<decltype(H.Last.Stats[0])>::type s{}; s.Kills = (i * 5) % 7; s.Dealt = 9000 - i * 870; H.Last.Stats.push_back(s); } page(FLtMenu::EOver::Result); }
	if (what == "lobby") { H.Stage = ELtStage::Lobby; H.Lobby.Code = "KRAB"; H.Lobby.Able = true; for (int i = 0; i < 5; i++) { Member m; m.Name = R[i].n; m.C = R[i].c; m.Team = R[i].t; m.You = i == 0; m.Host = i == 0; m.Ready = i % 2; H.Lobby.Members.push_back(m); } }
	SLtScreen S; SLtScreen::FArguments A; S.Construct(A, &H); if (argc > 7) H.Mouse = { atof(argv[7]), atof(argv[8]) }; FILE* real = SVG; SVG = fopen("/dev/null", "w"); for (int i = 0; i < 40; i++) M.Tick(.1, false, false, 0); M.PickAge = 9; { FSlateWindowElementList O; FGeometry g; g.Sz = { W, H_ }; S.OnPaint({}, g, {}, O, 0, {}, true); M.Tick(.1, false, false, 0); fclose(SVG); SVG = real;
	fprintf(SVG, "<svg xmlns='http://www.w3.org/2000/svg' width='%g' height='%g' viewBox='0 0 %g %g'>\n", W, H_, W, H_); S.OnPaint({}, g, {}, O, 0, {}, true); } fprintf(SVG, "</svg>\n"); fclose(SVG); return 0;
}
