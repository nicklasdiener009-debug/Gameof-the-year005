#pragma once
#include "CoreMinimal.h"

/// Writes how long every frame took, one line each: the whole frame and the game thread, in milliseconds.
class FFFMeasure
{
public:
	void Start();
	void Stop();

private:
	void Frame();
	void Write() const;

	FString File;
	TArray<FVector2f> Times;
	double Last = 0.0;
	FDelegateHandle OnFrame, OnExit;
};
