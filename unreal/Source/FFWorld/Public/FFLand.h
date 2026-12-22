#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFTileShape.h"
#include "FFLand.generated.h"

class UFFLandLooks;
class UFFLinkSubsystem;
class UMaterialInterface;
class UStaticMeshComponent;

/// Draws the land of the running game around the eyes: ground and water tile by tile, near ones
/// exactly as a body walks on them, and every tree and rock. All of it comes from the simulation
/// (ff_land and ff_tile), so what is seen is what stops a body.
UCLASS()
class FFWORLD_API AFFLand : public AActor
{
	GENERATED_BODY()

public:
	AFFLand();
	virtual void BeginPlay() override;
	virtual void Tick(float Seconds) override;

	/// Tiles that are still to be drawn or are drawn too coarsely for where the eyes are.
	int32 Waiting() const { return Todo.Num(); }

private:
	struct FTile
	{
		int32 Step = 0;
		TWeakObjectPtr<UStaticMeshComponent> Ground, Water;
	};
	struct FRaw
	{
		TArray<float> Heights, Water;
		TArray<uint8> Kinds;
	};

	bool Find();
	void Plan(FIntPoint Middle);
	void Draw(FIntPoint At, int32 Step);
	void Forget(FIntPoint At);
	/// What ff_tile says, kept for a while: every tile also needs the heights next to it.
	const FRaw* Read(FIntPoint At);
	UStaticMeshComponent* Build(const FFTileShape::Shape& Shape, FIntPoint At, UMaterialInterface* Material, const TCHAR* Slot);
	/// Collects trees and rocks from some more tiles, or puts one group of them up. False when all stand.
	bool Plant();

	UPROPERTY()
	TObjectPtr<UFFLandLooks> Looks;

	UFFLinkSubsystem* Link = nullptr;
	/// Tiles along a side, and the south-west corner in cm.
	int32 Tiles = 0;
	double Corner = 0.0;
	TMap<FIntPoint, FTile> Drawn;
	TMap<FIntPoint, FRaw> Known;
	/// The nearest is last.
	TArray<TPair<FIntPoint, int32>> Todo;
	FIntPoint Around = FIntPoint(MIN_int32, MIN_int32);

	struct FGroup
	{
		TArray<FTransform> Places;
	};
	/// By the sort, which of its shapes, and the square of land.
	TMap<TTuple<int32, int32, FIntPoint>, FGroup> Groups;
	TArray<FName> Sorts;
	int32 NextTile = 0;
	bool Planted = false;
};
