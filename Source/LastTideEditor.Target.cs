using UnrealBuildTool;

public class LastTideEditorTarget : TargetRules
{
	public LastTideEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new string[] { "LastTide", "LastTideShaders", "LastTideTools" });
	}
}
