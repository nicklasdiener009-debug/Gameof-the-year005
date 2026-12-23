// The quality level of the whole picture. What each level sets stands in Data/quality.json.

#include "Containers/Ticker.h"
#include "Dom/JsonObject.h"
#include "DynamicRHI.h"
#include "FFAdapt.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "RHIStats.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFQuality, Log, All);

namespace
{
	/// What a player has who never chose: middle.
	constexpr int32 Usual = 1;
	FFAdapt Pixels;
	bool bChosen = false;
	TArray<float> Chip;
	double Since = 0.0;

	/// Films, pictures and measurements say themselves what they are drawn with.
	bool IsPlayed()
	{
		return !GIsEditor && !IsRunningCommandlet() && !FApp::IsBenchmarking() && !FApp::IsUnattended();
	}
}

static void Apply(int32 Level)
{
	FString Text;
	TSharedPtr<FJsonObject> All;
	const TArray<TSharedPtr<FJsonValue>>* Levels = nullptr;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("Data/quality.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), All) || !All
		|| !All->TryGetArrayField(TEXT("levels"), Levels) || !Levels->IsValidIndex(Level))
	{
		UE_LOG(LogFFQuality, Error, TEXT("There is no quality level %d in Data/quality.json"), Level);
		return;
	}
	const TSharedPtr<FJsonObject> One = (*Levels)[Level]->AsObject();
	const TSharedPtr<FJsonObject> Set = One->GetObjectField(TEXT("set"));
	// The groups first: each sets many single settings, and those below stand above them.
	for (const bool bGroups : {true, false})
	{
		for (const auto& [Key, To] : Set->Values)
		{
			const FString Name(Key);
			if (Name.StartsWith(TEXT("sg.")) != bGroups)
			{
				continue;
			}
			if (IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(*Name))
			{
				// Above Config/DefaultEngine.ini, below the command line and the console.
				Found->Set(*To->AsString(), ECVF_SetByGameOverride);
			}
			else
			{
				UE_LOG(LogFFQuality, Warning, TEXT("There is no setting %s"), *Name);
			}
		}
	}
	UE_LOG(LogFFQuality, Display, TEXT("Quality level %d, %s"), Level, *One->GetStringField(TEXT("name")));
	bChosen = true;
	Pixels.Begin(float(Set->GetNumberField(TEXT("r.ScreenPercentage"))));
	Chip.Reset();
}

static void SetLevel(IConsoleVariable* Variable)
{
	if (const int32 Level = Variable->GetInt(); Level >= 0)
	{
		Apply(Level);
	}
	else if (IsPlayed())
	{
		Apply(Usual);
	}
}

static TAutoConsoleVariable<int32> Quality(TEXT("ff.Quality"), -1,
	TEXT("0 low, 1 middle, 2 high; -1 the usual one in play, and in films and measurements the settings as they are."), FConsoleVariableDelegate::CreateStatic(&SetLevel));

static TAutoConsoleVariable<int32> Adapt(TEXT("ff.Adapt"), 1, TEXT("1: draws fewer pixels while the graphics chip is too slow for 60 pictures a second."));

static bool Watch(float)
{
	if (!bChosen && Quality.GetValueOnGameThread() < 0)
	{
		Apply(Usual);
	}
	const double Now = FPlatformTime::Seconds();
	Chip.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
	if (Now - Since < 1.0)
	{
		return true;
	}
	Since = Now;
	// The middle one, so that a single hitch while land is loading changes nothing.
	Chip.Sort();
	const float Middle = Chip[Chip.Num() / 2];
	Chip.Reset();
	if (bChosen && Adapt.GetValueOnGameThread() && Pixels.Second(Middle))
	{
		if (IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
		{
			Found->Set(Pixels.Now, ECVF_SetByGameOverride);
			UE_LOG(LogFFQuality, Display, TEXT("%.1f ms on the graphics chip: drawn at %.0f%%"), Middle, Pixels.Now);
		}
	}
	return true;
}

static FDelayedAutoRegisterHelper Watching(EDelayedRegisterRunPhase::EndOfEngineInit, []
{
	if (IsPlayed())
	{
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Watch));
	}
});
