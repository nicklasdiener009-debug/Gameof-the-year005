#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFThings.generated.h"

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

	/// The shape of each kind of thing, by its name in the map.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, TObjectPtr<UStaticMesh>> Shapes;

	/// What is drawn only up to this many cm; everything else is drawn as far as it is seen.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, float> Reach;

	/// What throws no shadow: small growth, of which there is so much that its shadows cost more than all else.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TArray<FName> Shadowless;

	/// The places, in Data/Made.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	FString Places = TEXT("world/things.bin");
};
