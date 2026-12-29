// The line to the game server. What it says is kept until the game asks, so a match only ever changes between two frames.
#pragma once
#include <string>
#include "CoreMinimal.h"

class IWebSocket;

class FLtLine
{
public:
	~FLtLine() { Close(); }
	void Open(const FString& Address, const FString& Socket, const std::string& Hello);
	void Close();
	void Say(const std::string& Text);
	bool Up() const { return Sock.IsValid() || bKnocking; } // there is a line, or one is being made
	TArray<std::string> Heard; // since the last time you looked
	bool bLost = false, bEver = false; // the line is gone, and whether it was ever there

private:
	void Knock(const FString& Address, int32 Try);
	void Dial();
	TSharedPtr<IWebSocket> Sock;
	TSharedPtr<bool> Alive; // answers to an older call find this gone
	FString To; std::string First; bool bKnocking = false;
};
