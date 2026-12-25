// The quality level of the whole picture. What each level sets stands in Data/quality.json.

#include "Containers/Ticker.h"
#include "Dom/JsonObject.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "FFAdapt.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "RHIStats.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFQuality, Log, All);

namespace
{
	/// What a player has who never chose: middle.
	constexpr int32 Usual = 1;
	FFAdapt Pixels;
	/// The level that is on, and its steps to lighter detail for where the chip is too slow; each names all it changes.
	TSharedPtr<FJsonObject> Whole;
	TArray<TSharedPtr<FJsonObject>> Lighter;
	int32 Taken = 0;
	bool bChosen = false;
	TArray<float> Chip;
	double Since = 0.0;
	/// The longest picture of this second, in seconds. After a longer one than this the second tells nothing.
	float Longest = 0.f;
	constexpr float Hitch = .2f;

	/// Films, pictures and measurements say themselves what they are drawn with.
	bool IsPlayed()
	{
		return !GIsEditor && !IsRunningCommandlet() && !FApp::IsBenchmarking() && !FApp::IsUnattended();
	}
}

static void Put(const FString& Name, const FString& To)
{
	if (IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(*Name))
	{
		// Above Config/DefaultEngine.ini, below the command line and the console.
		Found->Set(*To, ECVF_SetByGameOverride);
	}
	else
	{
		UE_LOG(LogFFQuality, Warning, TEXT("There is no setting %s"), *Name);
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
			Put(Name, To->AsString());
		}
	}
	UE_LOG(LogFFQuality, Display, TEXT("Quality level %d, %s"), Level, *One->GetStringField(TEXT("name")));
	bChosen = true;
	Whole = Set;
	Lighter.Reset();
	Taken = 0;
	const TArray<TSharedPtr<FJsonValue>>* Steps = nullptr;
	if (One->TryGetArrayField(TEXT("ease"), Steps))
	{
		for (const TSharedPtr<FJsonValue>& Step : *Steps)
		{
			Lighter.Add(Step->AsObject());
		}
	}
	double OnFine = 0.0;
	One->TryGetNumberField(TEXT("fine_screen_wide"), OnFine);
	Pixels.Begin(float(Set->GetNumberField(TEXT("r.ScreenPercentage"))), Lighter.Num(), float(OnFine));
	Put(TEXT("r.ScreenPercentage"), FString::SanitizeFloat(Pixels.Now));
	Chip.Reset();
}

/// Every step names the same settings, so the last one taken says it all, and the level itself brings them back.
static void Ease()
{
	if (Lighter.IsEmpty() || Taken == Pixels.Eased)
	{
		return;
	}
	Taken = Pixels.Eased;
	const TSharedPtr<FJsonObject> From = Taken > 0 ? Lighter[Taken - 1] : Whole;
	for (const bool bGroups : {true, false})
	{
		for (const auto& [Key, Unused] : Lighter[0]->Values)
		{
			const FString Name(Key);
			if (Name.StartsWith(TEXT("sg.")) == bGroups)
			{
				Put(Name, From->GetStringField(Name));
			}
		}
	}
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

static TAutoConsoleVariable<int32> Adapt(TEXT("ff.Adapt"), 1, TEXT("1: draws less detail far away and then fewer pixels while the graphics chip is too slow for 60 pictures a second."));

static bool Watch(float Took)
{
	if (!bChosen && Quality.GetValueOnGameThread() < 0)
	{
		Apply(Usual);
	}
	const double Now = FPlatformTime::Seconds();
	Longest = FMath::Max(Longest, Took);
	Chip.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
	if (Now - Since < 1.0)
	{
		return true;
	}
	Since = Now;
	// The middle one, so that a single hitch while land is loading changes nothing.
	Chip.Sort();
	const float Middle = Longest < Hitch ? Chip[Chip.Num() / 2] : 0.f;
	Chip.Reset();
	Longest = 0.f;
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		const FIntPoint Size = GEngine->GameViewport->Viewport->GetSizeXY();
		if (bChosen && Size.X > 0 && Pixels.Fit(float(Size.X)))
		{
			Put(TEXT("r.ScreenPercentage"), FString::SanitizeFloat(Pixels.Now));
			UE_LOG(LogFFQuality, Display, TEXT("A window of %d by %d pixels: drawn at %.0f%%"), Size.X, Size.Y, Pixels.Now);
		}
	}
	if (bChosen && Adapt.GetValueOnGameThread() && Pixels.Second(Middle))
	{
		Ease();
		Put(TEXT("r.ScreenPercentage"), FString::SanitizeFloat(Pixels.Now));
		UE_LOG(LogFFQuality, Display, TEXT("%.1f ms on the graphics chip: %d steps lighter, drawn at %.0f%%"), Middle, Pixels.Eased, Pixels.Now);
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
