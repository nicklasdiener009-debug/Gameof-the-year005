#include "FFGameMode.h"

#include "Engine/World.h"
#include "FFBody.h"
#include "FFPlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AFFGameMode::AFFGameMode()
{
	DefaultPawnClass = AFFBody::StaticClass();
	PlayerControllerClass = AFFPlayerController::StaticClass();
}

void AFFGameMode::StartPlay()
{
	FString Folder;
	const bool bStage = FParse::Value(FCommandLine::Get(), TEXT("FFStage="), Folder);
	for (const FSoftClassPath& Part : bStage ? StageParts : Parts)
	{
		if (UClass* Class = Part.TryLoadClass<AActor>())
		{
			GetWorld()->SpawnActor<AActor>(Class);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("No such part: %s"), *Part.ToString());
		}
	}
	Super::StartPlay();
}
