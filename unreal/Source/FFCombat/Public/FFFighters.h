#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFFighters.generated.h"

class ACameraActor;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/// Two fighters who fight the recorded duel of Data/duel.txt, seen by a calm camera, then the game quits.
/// Only with -FFDuel; `python3 make.py duel --out=FOLDER` films it. Make/fighters.py makes what it draws with.
/// It decides nothing: strikes, hits and the winner come from the rules in crates/combat.
UCLASS()
class FFCOMBAT_API AFFFighters : public AActor
{
	GENERATED_BODY()

public:
	AFFFighters();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FInside;
	struct FSpark { FVector At, Way; float Left; };

	bool Build();
	void Advance(double Steps);
	void Draw(float Time);
	void Fall(int32 Who);
	void Sparks(float Time);
	void Look(float Time);

	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Swords;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Glow;
	UPROPERTY() TObjectPtr<UPointLightComponent> Flash;
	TSharedPtr<FInside> In;
	TArray<FSpark> Flying;
	/// In steps of the rules.
	double Clock = 0.0;
	double Asked = 0.0;
	FVector Middle = FVector::ZeroVector;
	double Round = 0.0;
	double Away = 0.0;
	bool bReady = false;
};
