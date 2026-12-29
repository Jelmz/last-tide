using UnrealBuildTool;

// Editor only: what the Python scripts in Tools/unreal need and the engine does not offer them.
public class LastTideTools : ModuleRules
{
	public LastTideTools(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		CppStandard = CppStandardVersion.Cpp20;
		PrivateDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "UnrealEd", "AssetRegistry", "SkeletalMeshUtilitiesCommon" });
	}
}
