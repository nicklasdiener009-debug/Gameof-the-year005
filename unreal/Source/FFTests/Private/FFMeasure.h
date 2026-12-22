#pragma once
#include "Containers/StaticArray.h"
#include "CoreMinimal.h"

/// Writes how long every frame took, one line each, in milliseconds: the whole frame, then the game thread, the
/// render thread, the thread that sends the work to the graphics chip, and the chip itself.
/// -FFProfileAt=30 puts the table of what the graphics chip did into the log, that many seconds after the start.
class FFFMeasure
{
public:
	void Start();
	void Stop();

private:
	void Frame();
	void Write() const;

	FString File;
	TArray<TStaticArray<float, 5>> Times;
	double Began = 0.0, ProfileAt = 0.0;
	double Last = 0.0;
	FDelegateHandle OnFrame, OnExit;
};
