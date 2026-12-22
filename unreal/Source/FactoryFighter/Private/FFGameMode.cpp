#include "FFGameMode.h"

#include "Engine/World.h"
#include "FFBody.h"
#include "FFPlayerController.h"

AFFGameMode::AFFGameMode()
{
	DefaultPawnClass = AFFBody::StaticClass();
	PlayerControllerClass = AFFPlayerController::StaticClass();
}

void AFFGameMode::StartPlay()
{
	for (const FSoftClassPath& Part : Parts)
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
