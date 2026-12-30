#include "LtLine.h"
#include "LtSay.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "IWebSocket.h"
#include "WebSocketsModule.h"

void FLtLine::Open(const FString& Address, const FString& Socket, const std::string& Hello)
{
	Close(); To = Socket; First = Hello; bLost = bEver = false; bKnocking = true; Alive = MakeShared<bool>(true); Knock(Address, 0);
}
// A server that has been asleep takes up to a minute to wake, longer than a line may take to open. So it is woken with an ordinary question first.
void FLtLine::Knock(const FString& Address, int32 Try)
{
	const FHttpRequestRef R = FHttpModule::Get().CreateRequest(); R->SetURL(Address + TEXT("/health")); R->SetVerb(TEXT("GET")); R->SetTimeout(75); R->SetActivityTimeout(75);
	R->OnProcessRequestComplete().BindLambda([this, Address, Try, W = TWeakPtr<bool>(Alive)](FHttpRequestPtr, FHttpResponsePtr A, bool bOk)
	{
		if (!W.IsValid()) return;
		if (bOk && A && A->GetResponseCode() == 200) Dial(); else if (Try < 1) Knock(Address, Try + 1); else { bKnocking = false; bLost = true; }
	});
	if (!R->ProcessRequest()) { bKnocking = false; bLost = true; }
}
void FLtLine::Dial()
{
	bKnocking = false; Sock = FModuleManager::LoadModuleChecked<FWebSocketsModule>("WebSockets").CreateWebSocket(To, FString()); const TWeakPtr<bool> W = Alive;
	Sock->OnConnected().AddLambda([this, W]() { if (!W.IsValid()) return; bEver = true; Say(First); });
	Sock->OnMessage().AddLambda([this, W](const FString& M) { if (!W.IsValid()) return; const FTCHARToUTF8 U(*M); Heard.Emplace(U.Get(), U.Length()); });
	Sock->OnConnectionError().AddLambda([this, W](const FString& Why) { if (!W.IsValid()) return; LT_SAY(Display, TEXT("LT no line: %s"), *Why); bLost = true; });
	Sock->OnClosed().AddLambda([this, W](int32 Code, const FString& Why, bool) { if (!W.IsValid()) return; LT_SAY(Display, TEXT("LT line closed: %d %s"), Code, *Why); bLost = true; });
	Sock->Connect();
}
void FLtLine::Close()
{
	Alive.Reset(); bKnocking = false; Heard.Reset(); bLost = false; if (Sock && Sock->IsConnected()) Sock->Close(); Sock.Reset();
}
void FLtLine::Say(const std::string& Text) { if (Sock && Sock->IsConnected()) Sock->Send(FString(UTF8_TO_TCHAR(Text.c_str()))); }
