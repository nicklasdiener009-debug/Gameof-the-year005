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
///
/// The chests of the big map (spots of the kind "cache") stand open while they are empty, and what lies or grows about
/// to be taken (spots of the kind "forage") is not there while it is taken.
UCLASS()
class FFWORLD_API AFFBlocks : public AActor
{
	GENERATED_BODY()

public:
	AFFBlocks();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Seconds) override;

private:
	void OnFrame(const FfFrame& Frame);
	/// Takes down what is drawn, and draws what stands on the land where the player is now.
	void PutUp();

	UFFLinkSubsystem* Link = nullptr;
	FDelegateHandle Listening;
	/// FfFrame.land of what is drawn.
	TOptional<uint32> Stood;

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

	/// Something to be taken: a few copies of one shape about its spot.
	struct FFind
	{
		/// Where it lies, in mm, as the game tells it.
		FIntVector At;
		/// Which of `Growing` it is among, and its first copy there.
		int32 Shape = 0, First = 0;
		TArray<FTransform, TInlineAllocator<4>> Copies;
		bool Taken = false;
	};
	TArray<FFind> Finds;
	UPROPERTY()
	TArray<TObjectPtr<class UInstancedStaticMeshComponent>> Growing;

	void PutUpFinds(const TArray<TPair<FString, FIntVector>>& Spots, const class UFFLandLooks& Looks);
	static FTransform Lie(const FChest& Chest, const FLidPart& Part);
};
