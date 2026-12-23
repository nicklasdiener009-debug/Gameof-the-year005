#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFBlocks.generated.h"

struct FfFrame;
class UFFLinkSubsystem;

/// Draws what stands on the land from the start, as the plain boxes that stop a body there: the buildings of an
/// expedition's land, and what lies about the team's start at home. The running game tells what stands
/// (ff_buildings), so a crossing to other land takes the old ones away and puts up the new ones. Where modelled
/// buildings were made for a land (a .ffmodels file), they are drawn instead of the boxes that they cover.
UCLASS()
class FFWORLD_API AFFBlocks : public AActor
{
	GENERATED_BODY()

public:
	AFFBlocks();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void OnFrame(const FfFrame& Frame);
	/// Takes down what is drawn, and draws what stands on the land where the player is now.
	void PutUp();

	UFFLinkSubsystem* Link = nullptr;
	FDelegateHandle Listening;
	/// FfFrame.land of what is drawn.
	TOptional<uint32> Stood;
};
