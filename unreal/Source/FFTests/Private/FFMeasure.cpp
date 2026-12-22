#include "FFMeasure.h"

#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "RHIStats.h"
#include "RenderTimer.h"

void FFFMeasure::Start()
{
	FParse::Value(FCommandLine::Get(), TEXT("FFProfileAt="), ProfileAt);
	if (!FParse::Value(FCommandLine::Get(), TEXT("FFMeasure="), File))
	{
		return;
	}
	Times.Reserve(100000);
	OnFrame = FCoreDelegates::OnEndFrame.AddRaw(this, &FFFMeasure::Frame);
	OnExit = FCoreDelegates::OnPreExit.AddRaw(this, &FFFMeasure::Write);
}

void FFFMeasure::Stop()
{
	FCoreDelegates::OnEndFrame.Remove(OnFrame);
	FCoreDelegates::OnPreExit.Remove(OnExit);
}

void FFFMeasure::Frame()
{
	const double Now = FPlatformTime::Seconds();
	if (Last > 0.0)
	{
		TStaticArray<float, 5>& T = Times.AddDefaulted_GetRef();
		T[0] = float((Now - Last) * 1000.0);
		T[1] = FPlatformTime::ToMilliseconds(GGameThreadTime);
		T[2] = FPlatformTime::ToMilliseconds(GRenderThreadTime);
		T[3] = FPlatformTime::ToMilliseconds(GRHIThreadTime);
		T[4] = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
	}
	else
	{
		Began = Now;
	}
	Last = Now;
	if (ProfileAt > 0.0 && Now - Began > ProfileAt)
	{
		ProfileAt = 0.0;
		IConsoleManager::Get().ProcessUserConsoleInput(TEXT("ProfileGPU"), *GLog, nullptr);
	}
}

void FFFMeasure::Write() const
{
	FString Text = TEXT("frame_ms,game_thread_ms,render_thread_ms,sending_thread_ms,graphics_chip_ms\n");
	for (const TStaticArray<float, 5>& T : Times)
	{
		Text += FString::Printf(TEXT("%.3f,%.3f,%.3f,%.3f,%.3f\n"), T[0], T[1], T[2], T[3], T[4]);
	}
	FFileHelper::SaveStringToFile(Text, *File);
}
