#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFAnimals.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
struct FfFrame;

/// Sheep in the pasture, geese in their pen, dogs at the kennel, and those of the villages and farmsteads: drawn from the pack's parts, or as plain shapes without them.
/// The game in the wild is plain shapes until it is drawn properly. Only to look at.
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
	struct FBeast;
	struct FWild;

	void OnFrame(const FfFrame& Frame);
	void Settle();
	void Fill(FYard& Yard);
	void Empty(FYard& Yard);
	USceneComponent* Joint(USceneComponent* On, const FVector& At);
	void Shape(USceneComponent* On, UStaticMesh* Mesh, const FVector& At, const FVector& Size, const FLinearColor& Colour);
	void FillWild(FBeast& Beast, uint32 What);
	void DrawWild(const FfFrame& Frame);
	void Remove(const FBeast& Beast);

	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> Ball;
	UPROPERTY() TObjectPtr<UStaticMesh> Box;
	/// Everything made, so that it is not collected.
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Parts;
	TSharedPtr<FInside> In;
	FDelegateHandle Listening;
};
