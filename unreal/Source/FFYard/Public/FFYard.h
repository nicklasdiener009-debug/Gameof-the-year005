#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFYard.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/// The forge yard: a place to stand in, not a factory yet. Its wheel, gears, hammer and belts
/// move by themselves; the simulation knows nothing of them.
///
/// Make/yard.py makes the models and Data/Made/yard.json. Without them the yard stays empty.
UCLASS()
class FFYARD_API AFFYard : public AActor
{
	GENERATED_BODY()

public:
	AFFYard();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FMover { UStaticMeshComponent* Part; FVector Axis; double Turns; };
	struct FFire { UPointLightComponent* Light; double Strength; double Phase; };
	struct FBelt
	{
		TArray<FVector> Points;
		TArray<double> Until;
		TArray<UInstancedStaticMeshComponent*> Goods;
		/// For each of Goods, where its copies were in the picture before.
		TArray<TArray<FTransform>> Before;
		double Apart;
		int32 Count;
		bool bTumbled;
	};

	bool Build();
	void Carry(FBelt& Belt) const;
	static FVector Along(const FBelt& Belt, double At, FVector& Way);

	TArray<FMover> Movers;
	TArray<FFire> Fires;
	TArray<FBelt> Belts;
	UStaticMeshComponent* Hammer = nullptr;
	double Beats = 1.0;
	double Time = 0.0;
};
