#pragma once
#include "CoreMinimal.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/Actor.h"
#include "FFOthers.generated.h"

/// The other players as plain shapes until the characters have their bodies here: a trunk, a head
/// and a nose that shows where they look, in the colour of their team.
UCLASS()
class FFPLAYER_API AFFOthers : public AActor
{
	GENERATED_BODY()

public:
	AFFOthers();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;

private:
	void OnFrame(const FfFrame& Frame);
	/// The shapes of one player, made when somebody first needs them and then kept.
	USceneComponent* Shape(int32 Index, uint32 Team);

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Bodies;
	TArray<uint32> Teams;
	FDelegateHandle Listening;
};
