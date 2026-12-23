#pragma once
#include "CoreMinimal.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/Actor.h"
#include "FFFinds.generated.h"

/// The very rare finds as plain shapes: a column of light that is seen from far off, and on the
/// ground, once it is down, a chest, a fallen star or wagons. The column is red when another team
/// holds the place or has it, blue when ours does, and gold while nobody does.
UCLASS()
class FFPLAYER_API AFFFinds : public AActor
{
	GENERATED_BODY()

public:
	AFFFinds();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;

private:
	/// One for each find shown: the column, and the things of each kind.
	struct FFindShape
	{
		TWeakObjectPtr<USceneComponent> Root, Column, Kinds[3];
		uint32 Holder = MAX_uint32;
	};

	void OnFrame(const FfFrame& Frame);

	TArray<FFindShape> Finds;
	FDelegateHandle Listening;
};
