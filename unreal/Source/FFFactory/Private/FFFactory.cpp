#include "FFFactory.h"

#include "HAL/IConsoleManager.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CoreDelegates.h"
#include "Modules/ModuleManager.h"

namespace
{
/**
 * How finely the game draws, from [FactoryFighter.Picture] in DefaultGame.ini. Unreal has a file of its own
 * for this, DefaultGameUserSettings.ini, but passes over it when an older one is saved, and then draws at
 * the highest level. What make.py or the console asks for still wins over this.
 */
void UseOurLevels()
{
	if (GIsEditor)
	{
		return;
	}
	TArray<FString> Lines;
	GConfig->GetSection(TEXT("FactoryFighter.Picture"), Lines, GGameIni);
	for (const FString& Line : Lines)
	{
		FString Name, Value;
		IConsoleVariable* Found = Line.Split(TEXT("="), &Name, &Value) ? IConsoleManager::Get().FindConsoleVariable(*Name) : nullptr;
		if (Found)
		{
			Found->Set(*Value, ECVF_SetByGameSetting);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("No such setting for the picture: %s"), *Line);
		}
	}
}
}

class FFFFactoryModule : public FDefaultModuleImpl
{
	virtual void StartupModule() override
	{
		FCoreDelegates::OnPostEngineInit.AddStatic(&UseOurLevels);
	}
};

IMPLEMENT_MODULE(FFFFactoryModule, FFFactory)
