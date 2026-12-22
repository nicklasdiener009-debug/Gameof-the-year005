#include "FFPlayerController.h"

#include "Camera/CameraComponent.h"
#include "Engine/GameInstance.h"
#include "FFBody.h"
#include "FFKeys.h"
#include "FFLinkSubsystem.h"
#include "FFReady.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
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
	const TCHAR* const Kept = TEXT("FactoryFighter.Looking");
}

void FFFLooking::Load()
{
	GConfig->GetDouble(Kept, TEXT("View"), View, GGameUserSettingsIni);
	GConfig->GetDouble(Kept, TEXT("Mouse"), Mouse, GGameUserSettingsIni);
	GConfig->GetBool(Kept, TEXT("UpsideDown"), bUpsideDown, GGameUserSettingsIni);
	// The file can hold anything.
	View = FMath::Clamp(View, 70.0, 120.0);
	Mouse = FMath::Clamp(Mouse, 20.0, 400.0);
}

void FFFLooking::Keep() const
{
	GConfig->SetDouble(Kept, TEXT("View"), View, GGameUserSettingsIni);
	GConfig->SetDouble(Kept, TEXT("Mouse"), Mouse, GGameUserSettingsIni);
	GConfig->SetBool(Kept, TEXT("UpsideDown"), bUpsideDown, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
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
	// The fixed walk looks the same on every computer.
	if (!bWalking)
	{
		Looking.Load();
	}
}

void AFFPlayerController::SetLooking(const FFFLooking& New)
{
	Looking = New;
	Looking.Keep();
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
	const auto Down = [this](const TCHAR* Action) { return IsInputKeyDown(FFKeys::Of(Action)); };
	Wish.Right = double(Down(TEXT("move_right"))) - double(Down(TEXT("move_left")));
	Wish.Forward = double(Down(TEXT("move_forward"))) - double(Down(TEXT("move_back")));
	Wish.bJump = Down(TEXT("jump"));
	Wish.bSprint = Down(TEXT("sprint"));
	float X = 0.f, Y = 0.f;
	GetInputMouseDelta(X, Y);
	const double Speed = MouseSpeed * Looking.Mouse / 100.0;
	Wish.TurnRight = X * Speed;
	Wish.TurnUp = Y * (Looking.bUpsideDown ? -Speed : Speed);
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
	if (bInControl && !Held && !bWalking)
	{
		for (const FFFAction& Action : FFKeys::All())
		{
			if (Action.Screen && WasInputKeyJustPressed(Action.Key))
			{
				OnScreenWanted.Broadcast(Action.Screen);
				break;
			}
		}
	}
	if (const AFFBody* Body = Cast<AFFBody>(GetPawn()))
	{
		Body->Camera->SetFieldOfView(float(Looking.View));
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
