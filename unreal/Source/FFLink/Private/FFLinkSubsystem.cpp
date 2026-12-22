#include "FFLinkSubsystem.h"

#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"

DEFINE_LOG_CATEGORY(LogFFLink);

void UFFLinkSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Wrong = Lib.Load();
	if (!Wrong.IsEmpty())
	{
		UE_LOG(LogFFLink, Error, TEXT("%s"), *Wrong);
		return;
	}

	FString Server, Name = TEXT("player"), Token, Code, Map;
	uint32 Team = 0;
	const TCHAR* Options = FCommandLine::Get();
	FParse::Value(Options, TEXT("FFServer="), Server);
	FParse::Value(Options, TEXT("FFName="), Name);
	FParse::Value(Options, TEXT("FFToken="), Token);
	FParse::Value(Options, TEXT("FFTeam="), Team);
	FParse::Value(Options, TEXT("FFCode="), Code);
	TArray<uint8> Land;
	if (FParse::Value(Options, TEXT("FFMap="), Map) && !FFileHelper::LoadFileToArray(Land, *Map))
	{
		Wrong = TEXT("The map can't be read: ") + Map;
		UE_LOG(LogFFLink, Error, TEXT("%s"), *Wrong);
		return;
	}

	const FTCHARToUTF8 ServerText(*Server), NameText(*Name), TokenText(*Token), CodeText(*Code);
	FfOpen How = {};
	How.size = sizeof(How);
	How.team = Team;
	How.address = Server.IsEmpty() ? nullptr : ServerText.Get();
	How.name = NameText.Get();
	How.token = Token.IsEmpty() ? nullptr : TokenText.Get();
	How.code = Code.IsEmpty() ? nullptr : CodeText.Get();
	How.map = Land.IsEmpty() ? nullptr : Land.GetData();
	How.map_size = Land.Num();
	ANSICHAR Why[512] = {};
	Running = Lib.open(FF_CLIENT_VERSION, &How, Why, sizeof(Why));
	if (!Running)
	{
		Wrong = UTF8_TO_TCHAR(Why);
		UE_LOG(LogFFLink, Error, TEXT("The game doesn't start: %s"), *Wrong);
		return;
	}
	// false: up to the next space, commas and all.
	const bool bHeld = FParse::Value(Options, TEXT("FFWeather="), HeldWeather, false);
	bWantsWeather = (bHeld && Server.IsEmpty()) || !FApp::IsUnattended();
	if (bHeld && !Server.IsEmpty())
	{
		UE_LOG(LogFFLink, Warning, TEXT("With a server the weather is the server's; -FFWeather is left out."));
		HeldWeather.Reset();
	}
	if (!LookUp())
	{
		UE_LOG(LogFFLink, Error, TEXT("-FFWeather=%s can't be read, see ff_weather in ff_game.h."), *HeldWeather);
	}
	FString Prepared, Steps;
	if (FParse::Value(Options, TEXT("FFPrepare="), Prepared))
	{
		if (!FFileHelper::LoadFileToString(Steps, *Prepared))
		{
			UE_LOG(LogFFLink, Error, TEXT("%s can't be read."), *Prepared);
		}
		else if (Lib.prepare(Running, TCHAR_TO_UTF8(*Steps), Why, sizeof(Why)) != FF_OK)
		{
			UE_LOG(LogFFLink, Error, TEXT("Not everything of %s was built: %s"), *Prepared, UTF8_TO_TCHAR(Why));
		}
	}
}

void UFFLinkSubsystem::Deinitialize()
{
	if (Running)
	{
		Lib.close(Running);
		Running = nullptr;
	}
	Super::Deinitialize();
}

void UFFLinkSubsystem::Advance(double Seconds)
{
	if (!Running)
	{
		return;
	}
	Lib.update(Running, uint64(FMath::Clamp(Seconds, 0.0, 1.0) * 1e6));
	const FfFrame* Now = Lib.frame(Running);
	if (!Now)
	{
		return;
	}
	if (Now->state == FF_ENDED && Wrong.IsEmpty())
	{
		Wrong = Now->ended ? FString(UTF8_TO_TCHAR(Now->ended)) : TEXT("The game has ended.");
		UE_LOG(LogFFLink, Warning, TEXT("%s"), *Wrong);
	}
	LookUp();
	OnFrame.Broadcast(*Now);
}

bool UFFLinkSubsystem::LookUp()
{
	if (!bWantsWeather)
	{
		return true;
	}
	Sky.size = sizeof(Sky);
	const bool bRead = Lib.weather(Running, HeldWeather.IsEmpty() ? nullptr : TCHAR_TO_UTF8(*HeldWeather), &Sky) == FF_OK;
	// The hour is only known once the server has let the player in.
	const FfFrame* Now = Lib.frame(Running);
	bWeather = bRead && Now && Now->state != FF_CONNECTING;
	return bRead;
}

const FfFrame* UFFLinkSubsystem::Frame() const
{
	return Running ? Lib.frame(Running) : nullptr;
}

uint32 UFFLinkSubsystem::Send(const FfWish& Wish)
{
	return Running ? Lib.send(Running, &Wish) : 0;
}
