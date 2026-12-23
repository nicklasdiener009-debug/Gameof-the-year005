#pragma once
#include "CoreMinimal.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/Actor.h"
#include "FFOthers.generated.h"

/// The other players as plain shapes until the characters have their bodies here: a trunk, a head
/// with a nose that shows where they look, and two arms, in the colour of their team. The arms show
/// what they do; a block in the right hand is what they hold, dark plates are what they wear.
///
/// Also the very rare finds: a column of light that is seen from far off, and on the ground, once
/// it is down, a chest, a fallen star or wagons. The column is red when another team holds the
/// place or has it, blue when ours does, and gold while nobody does.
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
	void ShowFinds(const FfFrame& Frame);

	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Bodies;
	TArray<FOther> Others;
	/// One for each find shown: the column, and the things of each kind.
	struct FFindShape
	{
		TWeakObjectPtr<USceneComponent> Root, Column, Kinds[3];
		uint32 Holder = MAX_uint32;
	};
	TArray<FFindShape> Finds;
	FDelegateHandle Listening;
};
