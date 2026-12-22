// The quality level of the whole picture. What each level sets stands in Data/quality.json.

#include "Dom/JsonObject.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFQuality, Log, All);

static void SetLevel(IConsoleVariable* Variable)
{
	const int32 Level = Variable->GetInt();
	if (Level < 0)
	{
		return;
	}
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
}

static TAutoConsoleVariable<int32> Quality(TEXT("ff.Quality"), -1,
	TEXT("0 low, 1 middle, 2 high; -1 leaves the settings as they are."), FConsoleVariableDelegate::CreateStatic(&SetLevel));
