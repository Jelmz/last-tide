// What the game says about itself, for the log. A finished build keeps no log, so in a test (-ltout=NAME) it is written to Saved/Film/NAME.log as well.
#pragma once
#include "CoreMinimal.h"

bool LtHeard(); // is somebody testing?
void LtNote(const FString& Line);
#define LT_SAY(Level, Text, ...) do { UE_LOG(LogTemp, Level, Text, ##__VA_ARGS__); if (LtHeard()) LtNote(FString::Printf(Text, ##__VA_ARGS__)); } while (0)
