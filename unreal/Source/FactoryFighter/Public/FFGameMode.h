#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "FFGameMode.generated.h"

class AFFMenus;
class AFFPlayerController;

/// Starts the game: the player, and one actor for every area that draws something.
UCLASS(Config = Game)
class FACTORYFIGHTER_API AFFGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AFFGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;

	/// Actors that are there once, from Config/DefaultGame.ini. An area adds its line there,
	/// so no module needs to know another.
	UPROPERTY(Config)
	TArray<FSoftClassPath> Parts;

	/// Instead of them with -FFStage: only what it takes to look at models.
	UPROPERTY(Config)
	TArray<FSoftClassPath> StageParts;

private:
	/// The menus and the player's side know nothing of each other.
	static void Connect(AFFMenus& Menus, AFFPlayerController& Player);
};
