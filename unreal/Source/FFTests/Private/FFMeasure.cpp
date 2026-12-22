#include "FFMeasure.h"

#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "RenderTimer.h"

void FFFMeasure::Start()
{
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
		Times.Emplace(float((Now - Last) * 1000.0), FPlatformTime::ToMilliseconds(GGameThreadTime));
	}
	Last = Now;
}

void FFFMeasure::Write() const
{
	FString Text = TEXT("frame_ms,game_thread_ms\n");
	for (const FVector2f& T : Times)
	{
		Text += FString::Printf(TEXT("%.3f,%.3f\n"), T.X, T.Y);
	}
	FFileHelper::SaveStringToFile(Text, *File);
}
