#pragma once
#include "CoreMinimal.h"
#include "FFWalk.h"
#include "GameFramework/PlayerController.h"
#include "FFPlayerController.generated.h"

class UFFLinkSubsystem;

/// Everything a player can do in one frame. Keys fill it, and so can a test.
struct FFFWish
{
	double Right = 0.0;
	double Forward = 0.0;
	/// Degrees to turn the view by.
	double TurnRight = 0.0;
	double TurnUp = 0.0;
	bool bJump = false;
	bool bSprint = false;
};

/// Turns input into wishes and puts the eyes where the Rust library says they are.
///
///     -FFWalk               the fixed walk of Data/walk.json, then quit; no input
///     -FFWalkFile=file      another path than Data/walk.json
///     -FFPictures=folder    with it: only save its fixed moments
UCLASS()
class FFPLAYER_API AFFPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void PlayerTick(float DeltaTime) override;

	/// The one way in for all input.
	void Act(const FFFWish& Wish);

	/// Every frame this instead of the keys, also while a screen is open. Nothing gives the keys back. For tests.
	void Hold(TOptional<FFFWish> Wish) { Held = MoveTemp(Wish); }

	/// False while a screen has the mouse. Then the body stands still.
	void SetInControl(bool bNow);
	bool IsInControl() const { return bInControl; }

	/// One line of help, for the menus to draw.
	FString Hint;
	/// How far taking away has come: 0 to 1.
	float TakingAway = 0.f;

private:
	FFFWish FromKeys() const;
	void FollowWalk(double DeltaTime);
	void PutEyes(const FVector& Place, const FRotator& Way);
	UFFLinkSubsystem* Link() const;

	double ViewYaw = 0.0;
	double ViewPitch = 0.0;
	bool bInControl = true;
	TOptional<FFFWish> Held;

	bool bWalking = false;
	FFFWalk Walk;
	double WalkTime = 0.0;
	/// The walk begins when everything is loaded, or after some patience.
	bool bLoaded = false;
	double Waiting = 0.0;
	FString Pictures;
	int32 NextPicture = 0;
};
