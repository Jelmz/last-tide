// Which build this is. Raise it before packing one for others: the launcher, the packing scripts and the main menu all go by it.
#pragma once

namespace LtBuild
{
	inline constexpr int Number = 3;
	inline constexpr const TCHAR* News = TEXT("https://raw.githubusercontent.com/Jelmz/last-tide/unreal-live/manifest.json"); // says which build is the newest
}
