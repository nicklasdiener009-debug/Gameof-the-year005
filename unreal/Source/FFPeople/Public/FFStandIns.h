#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFStandIns.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

/// A plain blade for everybody with a sword in the hand, where the fight rules have it. The bodies under it are
/// FFOthers'. It decides nothing: all of it comes from the library.
UCLASS()
class FFPEOPLE_API AFFStandIns : public AActor
{
	GENERATED_BODY()

public:
	AFFStandIns();
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY() TObjectPtr<UStaticMesh> Box;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Blades;
};
