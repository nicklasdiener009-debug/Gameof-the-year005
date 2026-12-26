#include "FFMicrophone.h"

#include "Async/Async.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"

namespace
{
	/// Seconds that it stays on after the last word: people talk in turns.
	constexpr double StaysOn = 8.0;
	/// Moments that the microphone hands over at once. About 20 ms.
	constexpr uint32 AtOnce = 1024;
}

FFFMicrophone::~FFFMicrophone()
{
	if (Working.IsValid())
	{
		Working.Wait();
	}
	if (Capture.IsStreamOpen())
	{
		Capture.AbortStream();
	}
}

void FFFMicrophone::Want(bool bTalking)
{
	const double Now = FPlatformTime::Seconds();
	if (bTalking)
	{
		Until = Now + StaysOn;
		if (!bTalked)
		{
			bMissing = false;
		}
	}
	bTalked = bTalking;
	if (Working.IsValid())
	{
		if (!Working.IsReady())
		{
			return;
		}
		const bool bDone = Working.Get();
		Working.Reset();
		bRunning = !bRunning && bDone;
		bMissing = !bDone;
	}
	const bool bWanted = Now < Until;
	if (bWanted == bRunning || (bWanted && bMissing))
	{
		return;
	}
	Working = Async(EAsyncExecution::ThreadPool, [this, bWanted]
	{
#if PLATFORM_WINDOWS
		// Its sound devices need this on every thread that touches them.
		FPlatformMisc::CoInitialize(ECOMModel::Multithreaded);
#endif
		if (!bWanted)
		{
			Capture.StopStream();
			Capture.CloseStream();
			return true;
		}
		Audio::FOnAudioCaptureFunction Came = [To = Heard](const void* Sound, int32 Moments, int32 Channels, int32 Rate, double, bool)
		{
			const FScopeLock Lock(&To->Using);
			// Another device, or nobody has fetched anything for a second.
			if (To->Channels != uint32(Channels) || To->Rate != uint32(Rate) || To->Samples.Num() > Rate * Channels)
			{
				To->Samples.Reset();
			}
			To->Channels = uint32(Channels);
			To->Rate = uint32(Rate);
			To->Samples.Append(static_cast<const float*>(Sound), Moments * Channels);
		};
		// One that opened and didn't start.
		if (Capture.IsStreamOpen())
		{
			Capture.CloseStream();
		}
		const Audio::FAudioCaptureDeviceParams Usual;
		return Capture.OpenAudioCaptureStream(Usual, MoveTemp(Came), AtOnce) && Capture.StartStream();
	});
}

void FFFMicrophone::Take(TArray<float>& Samples, uint32& OutChannels, uint32& OutRate)
{
	Samples.Reset();
	const FScopeLock Lock(&Heard->Using);
	Swap(Samples, Heard->Samples);
	OutChannels = Heard->Channels;
	OutRate = Heard->Rate;
}
