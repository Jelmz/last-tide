#include <filesystem>
#include <sstream>
#define private public
#include "LtHands.h"
#include "LtScreen.h"
#undef private
FILE* SVG; int Clips = 0; using namespace lt;
// Every page at every size and screen shape: each button is on the screen, clear of the others, found by the mouse, and reached and worked by the keyboard.
int Check(ALtHands& H, SLtScreen& S)
{
	using M_ = FLtMenu; using N = M_::ENav; M_& M = *H.Menu; int Bad = 0, Pages = 0, Seen = 0; const char* Name[] = { "menu", "private", "board", "graphics", "keys", "sound", "game", "pause", "lobby", "result" };
	auto tick = [&](int n = 1, bool click = false, bool hold = false) { for (int i = 0; i < n; i++) M.Tick(.1, click, hold, 0); }; auto away = [&] { H.Mouse = { -50, -50 }; tick(); H.Mouse = { -90, -90 }; tick(); };
	for (double z : { .7, 1., 1.2, 1.4 }) for (auto wh : { FVector2D(1920, 1080), FVector2D(3440, 1440), FVector2D(1440, 1080), FVector2D(1350, 1080) }) for (int p = 0; p < 10; p++)
	{
		const double Wide = wh.X / wh.Y * 1080; H.Eye.Wide = Wide; FLtPrefs::Get().UiScale = z; M.Over = M_::EOver::None; H.Stage = p == 7 || p == 9 ? ELtStage::Play : p == 8 ? ELtStage::Lobby : ELtStage::Menu; H.bRoom = p == 7;
		if (p == 1) M.Open(M_::EOver::Private); if (p == 2) M.Open(M_::EOver::Board); if (p >= 3 && p <= 6) { M.Open(M_::EOver::Settings); M.Tab = p - 3; } if (p == 7) M.Open(M_::EOver::Pause); if (p == 9) M.Open(M_::EOver::Result); M.Field.Reset(); away(); tick(4); Pages++;
		auto fail = [&](const std::string& why) { if (Bad++ < 30) printf("FAILED %s at %g on %gx%g: %s\n", Name[p], z, wh.X, wh.Y, why.c_str()); };
		const auto All = M.Spots; for (auto& q : All)
		{
			Seen++; if (q.Value.Min.X < 0 || q.Value.Min.Y < 0 || q.Value.Max.X > Wide || q.Value.Max.Y > 1080) fail(q.Key.S + " is off the screen");
			for (auto& o : All) if (&o != &q && q.Value.Min.X < o.Value.Max.X - .01 && o.Value.Min.X < q.Value.Max.X - .01 && q.Value.Min.Y < o.Value.Max.Y - .01 && o.Value.Min.Y < q.Value.Max.Y - .01) fail(q.Key.S + " lies over " + o.Key.S);
			H.Mouse = q.Value.GetCenter(); tick(); if (!(M.Now_ == q.Key)) fail("the mouse on " + q.Key.S + " finds '" + M.Now_.S + "'");
		}
		away(); M.Aim.Reset(); M.Nav(N::Down); tick(2); if (!M.bKeys || M.Aim.IsEmpty() || !M.Spots.Find(M.Aim)) { fail("the first key shows nothing"); continue; }
		std::vector<std::pair<FString, double>> Walk{ { M.Aim, M.Roll } }; auto been = [&](const FString& id) { for (auto& w : Walk) if (w.first == id) return true; return false; }; const auto Stops = M.Stops;
		for (size_t i = 0; i < Walk.size(); i++) for (N n : { N::Up, N::Down, N::Left, N::Right })
		{
			M.Aim = Walk[i].first; M.Roll = Walk[i].second; tick(); if (M.Turns.Contains(M.Aim) && (n == N::Left || n == N::Right)) continue; M.Nav(n); tick(2); const FBox2D* B = M.Spots.Find(M.Aim); if (!B) { fail(M.Aim.S + " is chosen but out of sight"); continue; }
			for (auto& s : M.Stops) if (s.Id == M.Aim && s.bList && (s.B.Min.Y < M.PaneAt.Min.Y - 1 || s.B.Max.Y > M.PaneAt.Max.Y + 1)) fail(M.Aim.S + " is only partly in sight"); if (!been(M.Aim)) Walk.push_back({ M.Aim, M.Roll });
		}
		for (auto& s : Stops) if (!been(s.Id)) fail("the arrows never reach " + s.Id.S); std::vector<FString> Tabbed; for (int i = 0; i < Stops.Num(); i++) { M.Nav(N::Next); tick(2); if (!M.Spots.Find(M.Aim)) fail("Tab loses " + M.Aim.S); if (std::find(Tabbed.begin(), Tabbed.end(), M.Aim) == Tabbed.end()) Tabbed.push_back(M.Aim); } if (int(Tabbed.size()) != Stops.Num()) fail("Tab misses some");
	}
	// What the keys do once they are there.
	auto want = [&](bool ok, const char* what) { printf("%s %s\n", ok ? "ok" : (Bad++, "FAILED"), what); }; FLtPrefs& F = FLtPrefs::Get(); H.Eye.Wide = 1920; F.UiScale = 1; H.Stage = ELtStage::Menu; auto on = [&](const char* id, N n) { M.Aim = id; M.bKeys = true; tick(); M.Nav(n); tick(2); };
	M.Over = M_::EOver::None; away(); on("settings", N::Press); want(M.Over == M_::EOver::Settings, "Enter opens a page"); on("tab3", N::Press); want(M.Tab == 3, "Enter opens a tab"); on("ui_scale", N::Right); want(fabs(F.UiScale - 1.05) < 1e-6, "right makes the interface larger"); on("ui_scale", N::Left); on("ui_scale", N::Left); want(fabs(F.UiScale - .95) < 1e-6, "left makes it smaller"); for (int i = 0; i < 20; i++) on("ui_scale", N::Right); want(F.UiScale == 1.4, "and it stops at the end");
	const bool Shake = F.bShake; on("shake", N::Left); want(F.bShake != Shake, "left turns a choice"); on("shake", N::Press); want(F.bShake == Shake, "Enter turns it back"); on("server", N::Press); want(M.Field == "server", "Enter starts writing"); M.Nav(N::Up); tick(2); want(M.Field.IsEmpty() && M.Aim == "ui_scale", "up leaves the box for the line above");
	F.UiScale = 1; away(); tick(3); FBox2D B = *M.Spots.Find("ui_scale"); H.Mouse = B.GetCenter(); tick(1, true, true); H.Mouse.X = B.Max.X - 9; double Was = 0; bool Still = true; for (int i = 0; i < 6; i++) { tick(1, false, true); if (i) Still &= F.UiScale == Was; Was = F.UiScale; } want(Still && Was == 1.4, "the slider holds still while it resizes the page"); tick(2); want(M.Ui == 1.4, "and the page follows when it is let go"); H.Mouse.Y += 300; tick(); want(!M.bKeys, "the mouse takes over again");
	printf("%d pages, %d buttons, %d failed\n", Pages, Seen, Bad); return Bad != 0;
}
int main(int argc, char** argv)
{
	double Size = 1; std::string Ways; { int n = 0; for (int i = 0; i < argc; i++) { const std::string q = argv[i]; if (q.rfind("size=", 0) == 0) Size = atof(q.c_str() + 5); else if (q.rfind("nav=", 0) == 0) Ways = q.substr(4); else argv[n++] = argv[i]; } argc = n; }
	std::string what = argv[1]; const bool bCheck = what == "check"; if (bCheck) argc = 2; const double W = argc > 3 ? atof(argv[3]) : 1920, H_ = argc > 4 ? atof(argv[4]) : 1080; SVG = fopen(bCheck ? "/dev/null" : argv[2], "w"); static ALtHands H; H.Menu = std::make_unique<FLtMenu>(H); FLtPrefs::Get().Load(); FLtPrefs::Get().UiScale = Size; FLtPrefs::Get().Kind = Cls::Fossil;
	static TArray<UTexture2D*> T; auto pic = [&](const char* s) { UTexture2D* t = new UTexture2D{ s }; H.Icons.Add(s, t); }; for (const char* s : SkillIds) pic(s); for (const char* s : { "logo", "logo_wet", "logo_foam", "stroke", "swash", "rule" }) pic(s); for (const char* s : ClsIds) { pic((std::string("card_") + s).c_str()); pic((std::string("cls_") + s).c_str()); }
	FLtEye& E = H.Eye; E.Wide = W / H_ * 1080; const double FX = 0, FY = 0; FVector Dir(.4545, .4545, .766); E.P = FVector(FX * 100, FY * 100, 0) + Dir * 3780; E.F = (Dir * -1).GetSafeNormal(); E.R = FVector(.7071, -.7071, 0); E.U = FVector(-.5417, -.5417, .6428);
	Client& G = H.Game; struct S_ { const char* n; Cls c; int t; double sx, sy, hp, was; bool dead; } R[8] = { { "Castaway", Cls::Fossil, 0, -9.4, -1.4, .82, .9 }, { "Marlow", Cls::Sea, 0, -3.4, 4.3, .96, .96 }, { "Brine", Cls::Mill, 0, 4.1, 1.6, .41, .58 }, { "Tamsin", Cls::Lamp, 0, 0, 30, 0, 0, true }, { "Rusk", Cls::Mill, 1, .2, -3., .67, .8 }, { "Wick", Cls::Lamp, 1, 10.2, -2.2, .74, .74 }, { "Hollis", Cls::Sea, 1, 20, 22, 1, 1 }, { "Pike", Cls::Fossil, 1, -22, 18, .22, .22 } };
	if (argc > 5) { R[0].c = Cls(atoi(argv[5])); FLtPrefs::Get().Kind = R[0].c; }
	for (int i = 0; i < 8; i++) { typename std::decay<decltype(G.Roster[0])>::type q{}; q.Name = R[i].n; q.C = R[i].c; q.Team = R[i].t; G.Roster.push_back(q); ViewUnit u; u.X = R[i].sx * .7071 - R[i].sy / .766 * .7071; u.Y = -R[i].sx * .7071 - R[i].sy / .766 * .7071; u.Max = 1950; u.Hp = R[i].hp * 1950; u.Flags = R[i].dead ? 0 : int(Alive); u.Storm = 4; u.Cd[2] = i ? 0 : .6; G.Shown.U.push_back(u); H.Soft.Add(i, { R[i].hp, R[i].was }); }
	G.Me = 0; G.bOwn = true; G.Shown.K = 56; G.Use.Left = 1; G.Use.Right = 2; G.Locked = argc > 6 ? 4 : -1; H.Now = 100; H.Wins[0] = 2; H.Wins[1] = 1; H.Goal = 5; H.Veil = 0; H.BannerA = 0; H.Stage = ELtStage::Play; H.Mouse = { -50, -50 };
	H.Numbers.Add({ 99.8, .8, FVector(G.Shown.U[4].X * 100 - 60, G.Shown.U[4].Y * 100, 250), "350", 54, FLinearColor(FColor(0xff, 0xd0, 0x70)), -90 }); H.Numbers.Add({ 99.8, .8, FVector(G.Shown.U[2].X * 100, G.Shown.U[2].Y * 100, 250), "50", 30, FLinearColor(FColor(0x8f, 0xe8, 0xff)), 60 });
	H.Feed.Add({ 97, "Wick butchered Tamsin", FLinearColor(FColor(0xff, 0xb3, 0xa4)), 330 }); H.Feed.Add({ 98, "Castaway butchered Hollis", FLinearColor(FColor(0xff, 0xf3, 0xdf)), 354 });
	FLtMenu& M = *H.Menu; M.PageAge = 9; M.OverAge = 9; auto page = [&](FLtMenu::EOver o) { if (o != FLtMenu::EOver::None) M.Open(o); };
	if (what == "won" || what == "low" || what == "down") // moments of a match: a round just won, nearly dead with a skill cooling down, and watching the others
	{
		if (what == "won") { H.Banner = "Your crew takes the round"; H.BannerA = 1; H.bFinished = true; H.NextAt = 104; H.Wins[0] = 3; }
		if (what == "low") { G.Shown.U[0].Hp = 310; H.Soft.Add(0, { .16, .31 }); G.Shown.U[0].Cd[1] = 2.4; G.Shown.U[0].Cd[2] = 3; G.Shown.K = 20; G.Locked = 4; }
		if (what == "down") { G.bOwn = false; G.Shown.U[0].Flags = 0; H.Soft.Add(0, { 0, 0 }); }
		what = "fight";
	}
	if (what == "newer") { M.Newer = 3; H.Launcher = "L.exe"; what = "menu"; }
	if (what != "fight" && what != "room") H.Stage = ELtStage::Menu; if (what == "room") { H.bRoom = true; H.Tally.N = 14; H.Tally.Sum = 4210; H.Tally.From = 92; H.Tally.Last = 99; H.Tally.Best = 350; } if (what == "board") page(FLtMenu::EOver::Board); if (what == "settings") page(FLtMenu::EOver::Settings); if (what == "keys") { page(FLtMenu::EOver::Settings); M.Tab = 1; } if (what == "private") page(FLtMenu::EOver::Private); if (what == "pause") { H.Stage = ELtStage::Play; page(FLtMenu::EOver::Pause); }
	if (what == "result" || bCheck) { H.Stage = ELtStage::Play; H.Last.Final = true; H.Last.Winner = 0; for (int i = 0; i < 8; i++) { typename std::decay<decltype(H.Last.Stats[0])>::type s{}; s.Kills = (i * 5) % 7; s.Dealt = 9000 - i * 870; H.Last.Stats.push_back(s); } page(FLtMenu::EOver::Result); }
	if (what == "lobby" || bCheck) { H.Stage = ELtStage::Lobby; H.Lobby.Code = "KRAB"; H.Lobby.Able = true; for (int i = 0; i < 5; i++) { Member m; m.Name = R[i].n; m.C = R[i].c; m.Team = R[i].t; m.You = i == 0; m.Host = i == 0; m.Ready = i % 2; H.Lobby.Members.push_back(m); } }
	SLtScreen S; SLtScreen::FArguments A; S.Construct(A, &H); if (argc > 7) H.Mouse = { atof(argv[7]), atof(argv[8]) }; FILE* real = SVG; SVG = fopen("/dev/null", "w"); for (int i = 0; i < 40; i++) M.Tick(.1, false, false, 0); if (bCheck) { H.Tally.N = 0; H.Launcher = "L.exe"; M.Newer = 3; return Check(H, S); } for (char c : Ways) { using N = FLtMenu::ENav; M.Nav(c == 'u' ? N::Up : c == 'd' ? N::Down : c == 'l' ? N::Left : c == 'r' ? N::Right : c == 't' ? N::Next : N::Press); M.Tick(.1, false, false, 0); M.Tick(.1, false, false, 0); } for (int i = 0; Ways.size() && i < 9; i++) M.Tick(.1, false, false, 0); M.PickAge = 9; { FSlateWindowElementList O; FGeometry g; g.Sz = { W, H_ }; S.OnPaint({}, g, {}, O, 0, {}, true); M.Tick(.1, false, false, 0); fclose(SVG); SVG = real;
	fprintf(SVG, "<svg xmlns='http://www.w3.org/2000/svg' width='%g' height='%g' viewBox='0 0 %g %g'>\n", W, H_, W, H_); S.OnPaint({}, g, {}, O, 0, {}, true); } fprintf(SVG, "</svg>\n"); fclose(SVG); return 0;
}
