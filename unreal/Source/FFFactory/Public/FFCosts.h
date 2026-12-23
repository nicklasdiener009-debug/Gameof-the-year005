#pragma once

#include "GameFramework/Actor.h"
#include "FFCosts.generated.h"

class ACameraActor;
class UInstancedStaticMeshComponent;

/**
 * Finds out what costs time: looks from fixed places, changes one setting after another and writes down
 * how long a picture takes. Only with -FFCosts=plan.json -FFCostsOut=folder; Make/costs.py writes the
 * plan and reads what comes out.
 */
UCLASS()
class FFFACTORY_API AFFCosts : public AActor
{
	GENERATED_BODY()

public:
	AFFCosts();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FView
	{
		FString Name;
		FVector Eye, On;
		double Wide;
		/** Eye and On count from where the player stands. */
		bool bPlayer;
	};
	struct FTrial
	{
		FString Name;
		TArray<TPair<FString, FString>> Set;
		/** Copies of models whose names begin like this are left out, beyond so many centimetres. */
		TArray<FString> Hide;
		int32 Beyond;
		bool bPicture;
		/** Writes into the log what each part of the picture took. */
		bool bParts;
	};

	bool Read(const FString& Plan);
	void Begin();
	void End();
	void Leave();

	UPROPERTY()
	TObjectPtr<ACameraActor> Camera;

	TArray<FView> Views;
	TArray<FTrial> Trials;
	/** What the settings of this trial were before it. */
	TArray<TPair<FString, FString>> Before;
	struct FHidden
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Copies;
		int32 From, To;
	};
	TArray<FHidden> Hidden;
	/** Per picture, in the order of the table: milliseconds, then calls and triangles. */
	TArray<TStaticArray<float, 7>> Times;
	FString Folder;
	int32 Settle = 30;
	int32 Measure = 40;
	/** Centimetres to the right with every picture. */
	double Step = 0.0;
	int32 View = 0;
	int32 Trial = 0;
	int32 Drawn = 0;
	double Last = 0.0;
	double WaitingSince = 0.0;
};
