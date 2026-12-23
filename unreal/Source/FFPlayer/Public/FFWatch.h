#pragma once
#include "CoreMinimal.h"

class UFFLinkSubsystem;

/// The eyes behind the main menu: slowly to and fro around a point, with nobody there. From Data/menu.json,
/// or from another file to film a place of the map (-FFWatch=FILE).
struct FFPLAYER_API FFFWatch
{
	bool Load(const FString& Path);
	/// Where the eyes are after so many seconds. False while there is no game to look at.
	bool At(const UFFLinkSubsystem& Game, double Time, FVector& Eyes, FRotator& Way);

private:
	/// Metres, degrees and seconds, as in the file.
	double East = 0.0;
	double North = 0.0;
	double Look = 0.0;
	double Far = 10.0;
	double Up = 2.0;
	double From = 0.0;
	double To = 0.0;
	double Seconds = 60.0;
	/// East and North count from the middle of the map and not from where the player stands.
	bool FromMiddle = false;
	/// Where the player stood at first, in Unreal's places.
	TOptional<FVector> Start;
};
