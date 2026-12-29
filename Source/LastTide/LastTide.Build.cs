using UnrealBuildTool;

public class LastTide : ModuleRules
{
	public LastTide(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		CppStandard = CppStandardVersion.Cpp20;
		CppCompileWarningSettings.UnsafeTypeCastWarningLevel = WarningLevel.Off;
		bUseUnity = false; // the rules keep small helpers of the same name in separate files
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "UMG", "Slate", "SlateCore", "Niagara", "WebSockets", "HTTP", "Json", "ProceduralMeshComponent", "ApplicationCore", "RHI", "RenderCore", "ImageWrapper" });
	}
}
