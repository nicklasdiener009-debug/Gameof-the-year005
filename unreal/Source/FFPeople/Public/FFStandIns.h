#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFStandIns.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

/// Jointed figures of plain shapes for the others: walking, looking, busy, holding, dressed, fighting, until they are drawn properly.
/// Bodies only while AFFPeople has no pack; sword fighters always. It decides nothing: all of it comes from the library.
UCLASS()
class FFPEOPLE_API AFFStandIns : public AActor
{
	GENERATED_BODY()

public:
	AFFStandIns();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FInside;
	struct FOne;

	int32 Make();

	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> Ball;
	UPROPERTY() TObjectPtr<UStaticMesh> Box;
	/// Everything made, so that it is not collected.
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Parts;
	TSharedPtr<FInside> In;
};
