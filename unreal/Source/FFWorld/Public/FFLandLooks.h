#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "FFLandLooks.generated.h"

class UMaterialInterface;
class UStaticMesh;

/// How one sort of tree or rock is drawn.
USTRUCT(BlueprintType)
struct FFFLandLook
{
	GENERATED_BODY()

	/// Taken in turn, so that no two neighbours look the same.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TArray<TObjectPtr<UStaticMesh>> Shapes;

	/// The size of the shape for a thing of size 1.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	float Size = 1.f;

	/// So many cm of it are in the ground at that size, so that no foot hangs over a slope.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	float Sunk = 0.f;
};

/// Everything the land is drawn with. Made by Make/brook.py, never by hand.
UCLASS(BlueprintType)
class FFWORLD_API UFFLandLooks : public UDataAsset
{
	GENERATED_BODY()

public:
	/// Shows litter, earth, stones and damp by the colour of the corners.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> Ground;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> Water;

	/// By the name of the sort in the map.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, FFFLandLook> Things;
};
