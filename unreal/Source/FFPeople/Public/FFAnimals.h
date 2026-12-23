#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFAnimals.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
struct FfFrame;

/// Sheep in the pasture, geese in their pen, dogs at the kennel: figures of plain shapes until the animals are drawn
/// properly. Only to look at.
UCLASS()
class FFPEOPLE_API AFFAnimals : public AActor
{
	GENERATED_BODY()

public:
	AFFAnimals();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FInside;
	struct FYard;

	void OnFrame(const FfFrame& Frame);
	void Fill(FYard& Yard);
	void Empty(FYard& Yard);

	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> Ball;
	UPROPERTY() TObjectPtr<UStaticMesh> Box;
	/// Everything made, so that it is not collected.
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Parts;
	TSharedPtr<FInside> In;
	FDelegateHandle Listening;
};
