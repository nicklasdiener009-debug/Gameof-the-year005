#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFBlocks.generated.h"

/// Draws the buildings that stand on a map from the start, as the plain boxes that stop a body there. They
/// come from the file with the ending .ffblocks beside the map given with -FFMap. Where a .ffmodels lies
/// beside the map too, its modelled buildings are drawn instead of the boxes they cover. What stops a body
/// is up to the simulation, which has the same boxes.
///
/// The chests of the big map (spots of the kind "cache") stand open while they are empty.
UCLASS()
class FFWORLD_API AFFBlocks : public AActor
{
	GENERATED_BODY()

public:
	AFFBlocks();
	virtual void BeginPlay() override;
	virtual void Tick(float Seconds) override;

private:
	/// A box of a chest's lid, as it lies shut, or the dark inside, which is only there when it is open.
	struct FLidPart
	{
		FVector Middle, Size;
		bool Inside;
	};
	struct FChest
	{
		/// Where it stands, in mm, as the game tells it.
		FIntVector At;
		/// The back edge of the lid, around which it swings.
		FVector Hinge;
		TArray<FLidPart> Parts;
		/// The number of its first part among the copies.
		int32 First = 0;
		bool Open = false;
	};
	TArray<FChest> Chests;
	UPROPERTY()
	TObjectPtr<class UInstancedStaticMeshComponent> Lids;

	static FTransform Lie(const FChest& Chest, const FLidPart& Part);
};
