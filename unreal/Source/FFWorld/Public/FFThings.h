#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "FFThings.generated.h"

class AStaticMeshActor;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UStaticMesh;

/// Trees, rocks and ore places of a piece of land, put up once when the game starts. They stand
/// as many copies of a few shapes, so the graphics card alone decides what is near enough.
/// Nothing here stops a body: that is up to the simulation, which knows the same things.
UCLASS()
class FFWORLD_API AFFThings : public AActor
{
	GENERATED_BODY()

public:
	AFFThings();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/// The shape of each kind of thing, by its name in the map.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, TObjectPtr<UStaticMesh>> Shapes;

	/// What is drawn only up to this many cm; everything else is drawn as far as it is seen.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, float> Reach;

	/// What throws no shadow: small growth, of which there is so much that its shadows cost more than all else.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TArray<FName> Shadowless;

	/// For a shape the simpler one that throws its shadow when ff.Land.SimpleShades is on.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<TObjectPtr<UStaticMesh>, TObjectPtr<UStaticMesh>> Shades;

	/// The places, in Data/Made.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	FString Places = TEXT("world/things.bin");

	/// The water of this piece, and what it looks like when ff.Land.PlainWater is on.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<AStaticMeshActor> Water;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> PlainWater;

private:
	/// Puts up everything, or again what the settings in ff.Land change.
	void PutUp(bool OnlySmall);

	/// What has a reach: grass and small plants.
	TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Small;
	FConsoleVariableSinkHandle Listening;
};
