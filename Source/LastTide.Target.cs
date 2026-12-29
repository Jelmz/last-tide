using UnrealBuildTool;

public class LastTideTarget : TargetRules
{
	public LastTideTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new string[] { "LastTide", "LastTideShaders" });
	}
}
