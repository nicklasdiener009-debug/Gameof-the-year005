#pragma once

#include "Engine/DataAsset.h"
#include "FFFactoryModels.generated.h"

class UMaterialParameterCollection;
class UStaticMesh;

/** Everything the factory is drawn with. Made by Make/factory.py, never by hand. */
UCLASS(BlueprintType)
class FFFACTORY_API UFFFactoryModels : public UDataAsset
{
	GENERATED_BODY()

public:
	/** The text for ff_draw_models: openings, ways of goods, fires and chimneys of every model. */
	UPROPERTY(EditAnywhere, Category = "Factory")
	FString Marks;

	/** In the order of Marks. The first one stands for everything that has no model yet. */
	UPROPERTY(EditAnywhere, Category = "Factory")
	TArray<TObjectPtr<UStaticMesh>> Models;

	/** Goods by the name of the item. */
	UPROPERTY(EditAnywhere, Category = "Factory")
	TMap<FString, TObjectPtr<UStaticMesh>> Goods;

	UPROPERTY(EditAnywhere, Category = "Factory")
	TObjectPtr<UStaticMesh> Fire;

	UPROPERTY(EditAnywhere, Category = "Factory")
	TObjectPtr<UStaticMesh> Smoke;

	/** Holds the clock of all factory materials: Time, and Before for the picture before this one. */
	UPROPERTY(EditAnywhere, Category = "Factory")
	TObjectPtr<UMaterialParameterCollection> Clock;
};
