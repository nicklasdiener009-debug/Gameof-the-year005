#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "FFLandBuilder.generated.h"

class ALandscape;
class UMaterialInterface;
class UStaticMesh;

/// What Python can't do by itself: make a landscape from a file of heights.
UCLASS()
class FFWORLDEDITOR_API UFFLandBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/// Makes a landscape in the open level. `File` holds Points * Points heights of 16 bits, X
	/// fastest. `Component` is how many squares lie along one side of a component, in two by
	/// two sections. Gives nothing when it fails, and says why in the log.
	UFUNCTION(BlueprintCallable, Category = "World")
	static ALandscape* BuildLandscape(const FString& File, int32 Points, int32 Component, FVector Location, FVector Scale, UMaterialInterface* Material);

	/// Sets from how many cm on each lighter version of a shape stands in, for a copy of full
	/// size and the usual view. The first is the shape itself, at 0. False when the numbers don't fit.
	UFUNCTION(BlueprintCallable, Category = "World")
	static bool SetSteps(UStaticMesh* Mesh, const TArray<float>& From);
};
