#pragma once
#include "CoreMinimal.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/Actor.h"
#include "FFOthers.generated.h"

/// The other players as plain shapes until the characters have their bodies here: a trunk, a head
/// with a nose that shows where they look, and two arms, in the colour of their team. The arms show
/// what they do; a block in the right hand is what they hold, dark plates are what they wear.
UCLASS()
class FFPLAYER_API AFFOthers : public AActor
{
	GENERATED_BODY()

public:
	AFFOthers();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;

private:
	/// The parts of one player that move or come and go.
	struct FOther
	{
		TWeakObjectPtr<USceneComponent> Head, Arms[2], Held, Worn[7];
		uint32 Team = MAX_uint32;
	};

	void OnFrame(const FfFrame& Frame);
	/// The shapes of one player, made when somebody first needs them and then kept.
	USceneComponent* Shape(int32 Index);
	static void Paint(USceneComponent* Body, const FOther& Other, const FLinearColor& Team);

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Bodies;
	TArray<FOther> Others;
	FDelegateHandle Listening;
};
