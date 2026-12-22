#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFStage.generated.h"

class ACameraActor;

/// Shows models in the light of the game, saves one picture from every view, and quits.
/// Only with -FFStage=folder for the pictures. Make/stage.py and Make/look.py prepare it.
UCLASS()
class FFLOOK_API AFFStage : public AActor
{
	GENERATED_BODY()

public:
	AFFStage();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FView { FString Name; FVector Eye; FVector On; double Wide; };

	bool Build();
	void Face(const FView& View);
	void Leave();

	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	TArray<FView> Views;
	FString Folder;
	FString Times;
	int32 Now = 0;
	/// Pictures drawn from this view so far; below 0 while Unreal still prepares things.
	int32 Drawn = -1;
	double Since = 0.0;
	double Started = 0.0;
};
