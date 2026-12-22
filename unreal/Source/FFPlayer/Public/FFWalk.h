#pragma once
#include "CoreMinimal.h"

/// The fixed walk of Data/walk.json, to film and to compare. The same every time.
struct FFPLAYER_API FFFWalk
{
	struct FPoint
	{
		double At;
		FVector Feet;
		FVector EyesOn;
	};

	bool Load();
	/// Smoothly through the points, without stopping at them. In Unreal's places.
	void At(double Time, FVector& Feet, FVector& EyesOn) const;

	double Seconds = 0.0;
	TArray<double> Pictures;

private:
	TArray<FPoint> Way;
};
