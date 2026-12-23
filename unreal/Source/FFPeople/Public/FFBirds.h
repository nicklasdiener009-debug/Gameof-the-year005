#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFBirds.generated.h"

class UInstancedStaticMeshComponent;

/// The birds near the eyes, as plain shapes: small ones over the woods, crows that fly up before whoever comes, and geese
/// passing high above. By day only. Only to look at; how they move is in FFFlocks.h.
UCLASS()
class FFPEOPLE_API AFFBirds : public AActor
{
	GENERATED_BODY()

public:
	AFFBirds();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	/// A square whose crows were frightened: when, and which way they went.
	struct FFright
	{
		double When = 0.0, Way = 0.0;
	};
	TMap<FIntPoint, FFright> Frights;
	const void* Of = nullptr;

	/// Bodies and wings, dark and light: copies of a ball and a cube that are placed anew in every picture.
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Shapes;
	TArray<FTransform> Places[4];
};
