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

	/// What of its region it takes its colour from: 0 nothing, 1 leaves, 2 needles, 3 rock.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	int32 Follows = 0;

	/// Up to so many metres it moves in the wind.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	float Sway = 0.f;
};

/// The shapes of one plant of FFGrowth.h.
USTRUCT(BlueprintType)
struct FFFGrowthLook
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TArray<TObjectPtr<UStaticMesh>> Shapes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	bool Shadow = true;

	/// Up to so many metres it moves in the wind.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	float Sway = 0.f;

	/// An animal in the air: without its movement it would lie on the ground.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	bool Flies = false;
};

/// Everything the land is drawn with. Made by Make/brook.py, never by hand.
UCLASS(BlueprintType)
class FFWORLD_API UFFLandLooks : public UDataAsset
{
	GENERATED_BODY()

public:
	/// Shows litter, earth, stones and damp by the colour of the corners, cliff and snow by their second
	/// place in a picture, and is tinted by the third and fourth.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> Ground;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> Water;

	/// The same water for slower computers: nobody sees into it.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> PlainWater;

	/// What plain boxes are built of. They have no picture coordinates; the picture lies along the world.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> Stone;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TObjectPtr<UMaterialInterface> Timber;

	/// By the name of the sort in the map.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, FFFLandLook> Things;

	/// For a shape the simpler one that throws its shadow when ff.Land.SimpleShades is on.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<TObjectPtr<UStaticMesh>, TObjectPtr<UStaticMesh>> Shades;

	/// By the name of the plant in FFGrowth.h.
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "World")
	TMap<FName, FFFGrowthLook> Growth;
};
