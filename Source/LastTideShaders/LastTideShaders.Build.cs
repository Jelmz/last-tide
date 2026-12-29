using UnrealBuildTool;

// Tells the engine where Shaders/ is, before any material is compiled.
public class LastTideShaders : ModuleRules
{
	public LastTideShaders(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PrivateDependencyModuleNames.AddRange(new string[] { "Core", "RenderCore" });
	}
}
