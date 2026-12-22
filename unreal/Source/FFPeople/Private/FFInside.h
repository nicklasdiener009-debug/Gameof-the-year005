#pragma once
#include "FFDoings.h"
#include "FFPeople.h"
#include "FFPersonBody.h"
#include "FFPersonPose.h"

DECLARE_LOG_CATEGORY_EXTERN(LogFFPeople, Log, All);

struct AFFPeople::FPerson
{
	TUniquePtr<FFPerson::PersonPose> Pose;
	int32 Body = INDEX_NONE;
	int32 Level = INDEX_NONE;
	/// Seconds since the pose was worked out, and since the person came.
	float Waited = 0.f;
	float Here = 0.f;
	bool bStillThere = true;
};

/// What the pieces of this module share and Unreal need not know. The poses keep pointing at Moves, so it never moves.
struct AFFPeople::FInside
{
	FFPerson::Moves Moves;
	FFPerson::Doings Doings;
	TArray<FFFPersonSuit> Suits;
	TMap<uint32, FPerson> People;
	/// Transports that carry their rider on their back.
	TSet<int32> Mounts;
	bool bMountsKnown = false;

	FFFPersonSuit ArmsSuit;
	TUniquePtr<FFPerson::PersonPose> ArmsPose;
	/// How far the arms are up in the picture, 0 to 1, and how far they are lifted into view, in degrees.
	float ArmsUp = 0.f;
	float ArmsLift = 0.f;
	/// How far below the eyes the hands are in each kind of work, in degrees.
	float Below[int32(FFPerson::Does::Many)] = {};
	/// The view that the arms follow a little late.
	FRotator Late = FRotator::ZeroRotator;
};
