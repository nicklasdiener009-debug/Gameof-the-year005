#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFStandIns.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

/// Plain shapes for everybody with a sword in the hand, until the fighters are drawn properly.
/// It decides nothing: places, blades and who lies on the ground come from the library.
UCLASS()
class FFPEOPLE_API AFFStandIns : public AActor
{
	GENERATED_BODY()

public:
	AFFStandIns();
	virtual void Tick(float DeltaTime) override;

private:
	struct FOne { USceneComponent* Root; UStaticMeshComponent* Body; UStaticMeshComponent* Head; UStaticMeshComponent* Blade; };

	int32 Make();

	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> Ball;
	UPROPERTY() TObjectPtr<UStaticMesh> Box;
	/// Everything made, so that it is not collected.
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Parts;
	TArray<FOne> Shown;
};
