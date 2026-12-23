#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFBlocks.generated.h"

/// Draws the buildings that stand on an extraction map from the start, as the plain boxes that stop a
/// body there. They come from the file with the ending .ffblocks beside the active map;
/// the big world has none. Where a .ffmodels lies beside the map too, its modelled buildings are drawn instead
/// of the boxes they cover. What stops a body is up to the simulation, which has the same boxes.
UCLASS()
class FFWORLD_API AFFBlocks : public AActor
{
	GENERATED_BODY()

public:
	AFFBlocks();
	virtual void BeginPlay() override;

private:
	FString Current;
	void DrawMap(const FString& Map);
};
