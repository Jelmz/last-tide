#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "ShaderCore.h"

class FLastTideShaders : public IModuleInterface
{
	virtual void StartupModule() override
	{
		const FString Dir = FPaths::Combine(FPaths::ProjectDir(), TEXT("Shaders"));
		if (FPaths::DirectoryExists(Dir)) AddShaderSourceDirectoryMapping(TEXT("/Lt"), Dir); // a packaged game carries compiled shaders only
	}
};
IMPLEMENT_MODULE(FLastTideShaders, LastTideShaders)
