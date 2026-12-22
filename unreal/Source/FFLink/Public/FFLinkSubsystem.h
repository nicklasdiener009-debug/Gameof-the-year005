#pragma once
#include "CoreMinimal.h"
#include "FFLibrary.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "FFLinkSubsystem.generated.h"

FFLINK_API DECLARE_LOG_CATEGORY_EXTERN(LogFFLink, Log, All);
DECLARE_MULTICAST_DELEGATE_OneParam(FFFOnFrame, const FfFrame&);

/// The running game: opens it, lets its time pass once a frame, and tells everyone who draws.
///
/// Options on the command line, all may be left out; without a server it is a land of its own:
///     -FFServer=host:port#fingerprint -FFName=Ada -FFTeam=0 -FFToken=... -FFCode=...
///     -FFMap=file     a map pack, the same as the server's; without it a small made-up land
///     -FFPrepare=file what stands there from the beginning, without a server: ff_prepare in ff_game.h
///     -FFWeather=hour=18.5,rain=0.6   without a server: holds the sky still for a film, see ff_weather in ff_game.h
UCLASS()
class FFLINK_API UFFLinkSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/// Called by the player's controller, once a frame and by nobody else.
	void Advance(double Seconds);

	/// Null when there is no game. What it holds is valid until the next `Advance`.
	const FfFrame* Frame() const;

	/// Day, night and weather at this moment, the same for every player. Null until the player is in, and in runs without a person that
	/// don't ask for weather, so that films and measurements keep the fixed light of Data/light.json.
	const FfWeather* Weather() const { return bWeather ? &Sky : nullptr; }

	/// Gives the number that the answer will carry, 0 for walking.
	uint32 Send(const FfWish& Wish);

	/// Empty while all is well, else what is wrong, for a person to read.
	const FString& Problem() const { return Wrong; }

	const FFFLibrary& Library() const { return Lib; }
	FfClient* Client() const { return Running; }

	/// After every `Advance`.
	FFFOnFrame OnFrame;

private:
	/// Gives false when -FFWeather can't be read.
	bool LookUp();

	FFFLibrary Lib;
	FfClient* Running = nullptr;
	FString Wrong;
	FfWeather Sky = {};
	FString HeldWeather;
	bool bWantsWeather = false;
	bool bWeather = false;
};
