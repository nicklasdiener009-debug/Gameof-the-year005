#pragma once
#include "CoreMinimal.h"

struct FFFWish;

/// What a player does by itself, from Data/act.json: real input, so the real body walks and builds.
struct FFPLAYER_API FFFAct
{
	bool Load();
	/// Everything wished between two moments.
	FFFWish Between(double From, double To) const;
	/// The eyes stay on whoever is armed and nearest.
	bool Faces(double Time) const;

	double Seconds = 0.0;

private:
	struct FDeed
	{
		double At = 0.0;
		double For = 0.0;
		double Right = 0.0;
		double Forward = 0.0;
		double TurnRight = 0.0;
		double TurnUp = 0.0;
		bool bJump = false;
		bool bSprint = false;
		bool bCrouch = false;
		uint32 Press = 0;
		uint32 Hold = 0;
		int32 Slot = INDEX_NONE;
		/// A sum of FF_STRIKE, FF_GUARD and FF_STEP_ASIDE.
		uint32 Blows = 0;
		bool bThrust = false;
		bool bWeapon = false;
		bool bFace = false;
	};
	TArray<FDeed> Deeds;
};
