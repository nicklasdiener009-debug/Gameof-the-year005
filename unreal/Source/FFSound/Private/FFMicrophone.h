#pragma once
#include "Async/Future.h"
#include "AudioCaptureCore.h"
#include "CoreMinimal.h"

/// The usual microphone of the computer. It is opened the first time somebody talks, never before, and stops a moment
/// after they are done, so that the computer's own sign for it goes out.
class FFFMicrophone
{
public:
	~FFFMicrophone();

	/// Once a picture. Opening and closing take a while and happen beside the game.
	void Want(bool bTalking);
	/// What came since the last time. Says how many channels and moments a second.
	void Take(TArray<float>& Samples, uint32& OutChannels, uint32& OutRate);
	/// It could not be opened. Tried again the next time somebody talks.
	bool IsMissing() const { return bMissing; }

private:
	struct FHeard
	{
		FCriticalSection Using;
		TArray<float> Samples;
		uint32 Channels = 0;
		uint32 Rate = 0;
	};

	/// Shared with the thread of the microphone, which may still be telling something when this is gone.
	TSharedRef<FHeard> Heard = MakeShared<FHeard>();
	Audio::FAudioCapture Capture;
	TFuture<bool> Working;
	bool bRunning = false;
	bool bMissing = false;
	bool bTalked = false;
	double Until = 0.0;
};
