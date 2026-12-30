#include "LtSay.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

static const FString& Whose() { static const FString N = [] { FString Q; FParse::Value(FCommandLine::Get(), TEXT("-ltout="), Q); return Q; }(); return N; }
bool LtHeard() { return !Whose().IsEmpty(); }
void LtNote(const FString& Line)
{
	static const FString File = [] { const FString Q = FPaths::ProjectSavedDir() / TEXT("Film") / Whose() + TEXT(".log"); IFileManager::Get().Delete(*Q, false, false, true); return Q; }();
	FFileHelper::SaveStringToFile(Line + LINE_TERMINATOR, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
}
