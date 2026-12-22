#include "FFPlayerController.h"

#include "Engine/GameInstance.h"
#include "FFLinkSubsystem.h"
#include "FFReady.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	/// Of the eyes above the feet. The library will say this, evened out over steps.
	constexpr double EyesUp = 166.0;
	/// Degrees for each point the mouse moves.
	constexpr double MouseSpeed = 0.126;
	/// Seconds that the fixed walk waits for models and pictures at most.
	constexpr double Patience = 180.0;
}

void AFFPlayerController::BeginPlay()
{
	Super::BeginPlay();
	bWalking = FParse::Param(FCommandLine::Get(), TEXT("FFWalk"));
	FParse::Value(FCommandLine::Get(), TEXT("FFPictures="), Pictures);
	if (bWalking && !Walk.Load())
	{
		UE_LOG(LogFFLink, Error, TEXT("Data/walk.json can't be read."));
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
		bWalking = false;
	}
	SetInControl(!bWalking);
}

void AFFPlayerController::SetInControl(bool bNow)
{
	bInControl = bNow;
	bShowMouseCursor = !bNow && !bWalking;
	if (bNow)
	{
		SetInputMode(FInputModeGameOnly());
	}
	else
	{
		SetInputMode(FInputModeGameAndUI());
	}
}

UFFLinkSubsystem* AFFPlayerController::Link() const
{
	const UGameInstance* Game = GetGameInstance();
	return Game ? Game->GetSubsystem<UFFLinkSubsystem>() : nullptr;
}

FFFWish AFFPlayerController::FromKeys() const
{
	FFFWish Wish;
	const auto Key = [this](const FKey& Which) { return IsInputKeyDown(Which) ? 1.0 : 0.0; };
	Wish.Right = Key(EKeys::D) - Key(EKeys::A);
	Wish.Forward = Key(EKeys::W) - Key(EKeys::S);
	Wish.bJump = IsInputKeyDown(EKeys::SpaceBar);
	Wish.bSprint = IsInputKeyDown(EKeys::LeftShift);
	float X = 0.f, Y = 0.f;
	GetInputMouseDelta(X, Y);
	Wish.TurnRight = X * MouseSpeed;
	Wish.TurnUp = Y * MouseSpeed;
	return Wish;
}

void AFFPlayerController::Act(const FFFWish& Wish)
{
	ViewYaw = FRotator::NormalizeAxis(ViewYaw + Wish.TurnRight);
	ViewPitch = FMath::Clamp(ViewPitch + Wish.TurnUp, -88.8, 88.8);
	// Diagonally as fast as straight on.
	FVector2D Way(Wish.Right, Wish.Forward);
	if (Way.SizeSquared() > 1.0)
	{
		Way.Normalize();
	}
	FfWish Move = {};
	Move.size = sizeof(Move);
	Move.what = FF_MOVE;
	Move.right = FMath::RoundToInt32(Way.X * 127.0);
	Move.forward = FMath::RoundToInt32(Way.Y * 127.0);
	Move.turn = FFPlace::Turn(ViewYaw);
	Move.jump = Wish.bJump;
	Move.sprint = Wish.bSprint;
	if (UFFLinkSubsystem* Game = Link())
	{
		Game->Send(Move);
	}
}

void AFFPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (!bWalking)
	{
		Act(Held ? *Held : bInControl ? FromKeys() : FFFWish());
	}
	UFFLinkSubsystem* Game = Link();
	if (Game)
	{
		Game->Advance(DeltaTime);
	}
	if (bWalking)
	{
		FollowWalk(DeltaTime);
	}
	else if (const FfFrame* Frame = Game ? Game->Frame() : nullptr)
	{
		PutEyes(FFPlace::Vector(Frame->me.feet) + FVector(0.0, 0.0, EyesUp), FRotator(ViewPitch, ViewYaw, 0.0));
	}
}

void AFFPlayerController::PutEyes(const FVector& Place, const FRotator& Way)
{
	SetControlRotation(Way);
	if (APawn* Body = GetPawn())
	{
		Body->SetActorLocationAndRotation(Place, Way);
	}
}

void AFFPlayerController::FollowWalk(double DeltaTime)
{
	FVector Feet, EyesOn;
	Walk.At(WalkTime, Feet, EyesOn);
	const FVector Eyes = Feet + FVector(0.0, 0.0, EyesUp);
	PutEyes(Eyes, (EyesOn - Eyes).Rotation());
	if (!bLoaded)
	{
		const double Now = FPlatformTime::Seconds();
		Waiting = Waiting > 0.0 ? Waiting : Now;
		// A moment at least, so that everything has been seen once.
		bLoaded = Now - Waiting > 2.0 && (FFReady::Missing(GetWorld()) == 0 || Now - Waiting > Patience);
		return;
	}
	if (!Pictures.IsEmpty() && Walk.Pictures.IsValidIndex(NextPicture) && WalkTime >= Walk.Pictures[NextPicture])
	{
		const FString File = Pictures / FString::Printf(TEXT("%04.1f.png"), Walk.Pictures[NextPicture]);
		FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(File), true, false);
		++NextPicture;
	}
	if (WalkTime >= Walk.Seconds)
	{
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
	}
	WalkTime += DeltaTime;
}
