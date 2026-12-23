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
	/// Of the eyes above the feet, on the fixed walk.
	constexpr double EyesUp = 166.0;
	/// Degrees for each point the mouse moves.
	constexpr double MouseSpeed = 0.126;
	/// Degrees by which the view widens in a full run.
	constexpr double Wider = 6.0;
	/// Seconds that the fixed walk waits for models and pictures at most.
	constexpr double Patience = 180.0;
	const TCHAR* const Kept = TEXT("FactoryFighter.Looking");
}

void FFFLooking::Load()
{
	GConfig->GetDouble(Kept, TEXT("View"), View, GGameUserSettingsIni);
	GConfig->GetDouble(Kept, TEXT("Mouse"), Mouse, GGameUserSettingsIni);
	GConfig->GetDouble(Kept, TEXT("Camera"), Camera, GGameUserSettingsIni);
	GConfig->GetBool(Kept, TEXT("UpsideDown"), bUpsideDown, GGameUserSettingsIni);
	// The file can hold anything.
	View = FMath::Clamp(View, 70.0, 120.0);
	Mouse = FMath::Clamp(Mouse, 20.0, 400.0);
	Camera = FMath::Clamp(Camera, 0.0, 100.0);
}

void FFFLooking::Keep() const
{
	GConfig->SetDouble(Kept, TEXT("View"), View, GGameUserSettingsIni);
	GConfig->SetDouble(Kept, TEXT("Mouse"), Mouse, GGameUserSettingsIni);
	GConfig->SetDouble(Kept, TEXT("Camera"), Camera, GGameUserSettingsIni);
	GConfig->SetBool(Kept, TEXT("UpsideDown"), bUpsideDown, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

void AFFPlayerController::BeginPlay()
{
	Super::BeginPlay();
	Tool = GetWorld()->SpawnActor<AFFHands>();
	bWalking = FParse::Param(FCommandLine::Get(), TEXT("FFWalk"));
	FParse::Value(FCommandLine::Get(), TEXT("FFPictures="), Pictures);
	FParse::Value(FCommandLine::Get(), TEXT("FFWatchFor="), WatchFor);
	if (bWalking && !Walk.Load())
	{
		UE_LOG(LogFFLink, Error, TEXT("Data/walk.json can't be read."));
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
		bWalking = false;
	}
	bWatching = !bWalking && Link() && Link()->IsMenu();
	if (bWatching && !Watch.Load())
	{
		UE_LOG(LogFFLink, Error, TEXT("Data/menu.json can't be read."));
	}
	bActing = !bWalking && !bWatching && FCString::Strifind(FCommandLine::Get(), TEXT("-FFAct")) != nullptr;
	if (bActing && !Script.Load())
	{
		UE_LOG(LogFFLink, Error, TEXT("Data/act.json can't be read."));
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
		bActing = false;
	}
	SetInControl(!bWalking);
	// What is filmed looks the same on every computer.
	if (!bWalking && !bActing)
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
	Wish.bWeapon = WasInputKeyJustPressed(FFKeys::Of(TEXT("weapon")));
	const UFFLinkSubsystem* Game = Link();
	const FfFrame* Frame = Game ? Game->Frame() : nullptr;
	if (Frame && Frame->fights && Frame->fights->armed)
	{
		// The same buttons as for building, which has nothing to do while a weapon is out.
		Wish.Blows = (IsInputKeyDown(FFKeys::Of(TEXT("build_place"))) ? FF_STRIKE : 0)
			| (IsInputKeyDown(FFKeys::Of(TEXT("build_cancel"))) ? FF_GUARD : 0) | (Down(TEXT("jump")) ? FF_STEP_ASIDE : 0);
		Wish.Thrust = IsInputKeyDown(FFKeys::Of(TEXT("build_pick"))) ? 1 : 0;
		Wish.bJump = false;
	}
	else
	{
		Wish.Fingers = FingersFromKeys();
	}
	return Wish;
}

FFFFingers AFFPlayerController::FingersFromKeys() const
{
	FFFFingers Fingers;
	const auto Key = [&](const FKey& Of, uint32 Means)
	{
		Fingers.Held |= IsInputKeyDown(Of) ? Means : 0;
		Fingers.Pressed |= WasInputKeyJustPressed(Of) ? Means : 0;
	};
	Key(FFKeys::Of(TEXT("build_place")), FF_KEY_PLACE);
	Key(FFKeys::Of(TEXT("build_remove")), FF_KEY_REMOVE);
	Key(FFKeys::Of(TEXT("build_many")), FF_KEY_MANY);
	Key(FFKeys::Of(TEXT("build_rotate")), IsInputKeyDown(FFKeys::Of(TEXT("sprint"))) ? FF_KEY_TURN_BACK : FF_KEY_TURN);
	Key(FFKeys::Of(TEXT("build_grid")), FF_KEY_GRID);
	Key(FFKeys::Of(TEXT("build_cancel")), FF_KEY_BACK);
	Key(FFKeys::Of(TEXT("build_lock")), FF_KEY_KEEP);
	Key(FFKeys::Of(TEXT("build_pick")), FF_KEY_SAME);
	Key(FFKeys::Of(TEXT("build_copy")), FF_KEY_COPY);
	Key(FFKeys::Of(TEXT("build_undo")), FF_KEY_UNDO);
	Key(FFKeys::Of(TEXT("build_redo")), FF_KEY_REDO);
	Key(FFKeys::Of(TEXT("interact")), FF_KEY_USE);
	Key(EKeys::Right, FF_KEY_RIGHT);
	Key(EKeys::Left, FF_KEY_LEFT);
	Key(EKeys::Up, FF_KEY_AWAY);
	Key(EKeys::Down, FF_KEY_NEAR);

	const auto Notch = [this](const TCHAR* Action, const FKey& Wheel)
	{
		return int32(WasInputKeyJustPressed(FFKeys::Of(Action))) + int32(WasInputKeyJustPressed(Wheel));
	};
	Fingers.Raise = Notch(TEXT("build_raise"), EKeys::MouseScrollUp) - Notch(TEXT("build_lower"), EKeys::MouseScrollDown);

	const FKey Numbers[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five,
		EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero};
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Numbers)); ++I)
	{
		if (WasInputKeyJustPressed(Numbers[I]))
		{
			Fingers.Slot = I;
		}
	}
	return Fingers;
}

void AFFPlayerController::Take(const FString& Kind, const FString& Id)
{
	if (UFFLinkSubsystem* Game = Link(); Game && Tool)
	{
		Tool->Hold(*Game, Kind, Id);
	}
}

void AFFPlayerController::Act(const FFFWish& Wish)
{
	UFFLinkSubsystem* Game = Link();
	const FfFrame* Frame = Game ? Game->Frame() : nullptr;
	const bool bArmed = Frame && Frame->fights && Frame->fights->armed;
	double Turn = Wish.TurnRight, Tip = Wish.TurnUp;
	bool bBow = false;
	for (size_t I = 0; bArmed && I < Frame->fights->sword_count; ++I)
	{
		bBow |= Frame->fights->swords[I].own && Frame->fights->swords[I].weapon == 5;
	}
	if (bBow)
	{
		// A bow shoots where the eyes look.
		HandYaw = 0.0;
		HandPitch = FMath::Clamp(ViewPitch + Tip, -70.0, 85.0);
	}
	else if (bArmed)
	{
		// The mouse moves the weapon, and the eyes follow by a third. At the end of the arm's reach the body turns.
		const double Hand = HandYaw + Turn * 2.0 / 3.0;
		HandYaw = FMath::Clamp(Hand, -110.0, 110.0);
		Turn = Turn / 3.0 + (Hand - HandYaw);
		HandPitch = FMath::Clamp(HandPitch + Tip, -70.0, 85.0);
		Tip /= 3.0;
	}
	else
	{
		HandYaw = 0.0;
		HandPitch = 50.0;
	}
	ViewYaw = FRotator::NormalizeAxis(ViewYaw + Turn);
	ViewPitch = FMath::Clamp(ViewPitch + Tip, -88.8, 88.8);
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
	if (bArmed)
	{
		Move.what = FF_FIGHT;
		Move.yaw = float(HandYaw);
		Move.pitch = float(HandPitch);
		Move.reach = Wish.Thrust;
		Move.buttons = Wish.Blows;
	}
	if (Game)
	{
		if (Wish.bWeapon)
		{
			FfWish Weapon = {};
			Weapon.size = sizeof(Weapon);
			Weapon.what = bArmed ? FF_SHEATHE : FF_DRAW;
			Game->Send(Weapon);
		}
		Game->Send(Move);
	}
}

void AFFPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	FFFWish Wish;
	if (!bWalking && !bWatching)
	{
		Wish = Held ? *Held : bActing ? FromAct(DeltaTime) : bInControl ? FromKeys() : FFFWish();
		Act(Wish);
	}
	if (bInControl && !Held && !bWalking && !bWatching && !bActing)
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
	UFFLinkSubsystem* Game = Link();
	if (Game && Tool && bInControl && !Held && !bWalking && !bWatching && !bActing
		&& WasInputKeyJustPressed(FFKeys::Of(TEXT("go_home"))))
	{
		Tool->GoHome(*Game);
	}
	if (Game)
	{
		Game->Advance(DeltaTime);
	}
	if (bWalking)
	{
		FollowWalk(DeltaTime);
	}
	else if (bWatching)
	{
		if (Game)
		{
			FollowWatch(*Game, DeltaTime);
		}
	}
	else if (Game && Game->Frame())
	{
		FollowBody(*Game, Wish.Fingers, DeltaTime);
	}
}

void AFFPlayerController::FollowBody(UFFLinkSubsystem& Game, const FFFFingers& Fingers, double Seconds)
{
	const FfEyes* Eyes = Game.Library().eyes(Game.Client(), Seconds, Looking.Camera / 100.0, FFPlace::Turn(ViewYaw));
	if (!Eyes)
	{
		return;
	}
	const FVector Place = FFPlace::Vector(Eyes->place);
	// Leaning to the left is a roll against the clock.
	PutEyes(Place, FRotator(ViewPitch - FMath::RadiansToDegrees(Eyes->jolt), ViewYaw, -FMath::RadiansToDegrees(Eyes->tilt)));
	if (const AFFBody* Body = Cast<AFFBody>(GetPawn()))
	{
		Body->Camera->SetFieldOfView(float(Looking.View + Wider * Eyes->haste));
	}
	if (Tool)
	{
		// Where the player aims, without the sway of the head.
		Tool->Follow(Game, Place, FRotator(ViewPitch, ViewYaw, 0.0).Vector(), Fingers, Seconds, !bInControl && !Held);
	}
}

void AFFPlayerController::FollowWatch(const UFFLinkSubsystem& Game, double Seconds)
{
	FVector Eyes;
	FRotator Way;
	if (Watch.At(Game, WatchTime, Eyes, Way))
	{
		PutEyes(Eyes, Way);
		WatchTime += WatchFor <= 0.f || IsLoaded() ? Seconds : 0.0;
	}
	if (WatchFor > 0.f && WatchTime >= WatchFor / 2 && NextPicture == 0)
	{
		TakePicture();
	}
	if (WatchFor > 0.f && WatchTime >= WatchFor)
	{
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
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

bool AFFPlayerController::IsLoaded()
{
	if (!bLoaded)
	{
		const double Now = FPlatformTime::Seconds();
		Waiting = Waiting > 0.0 ? Waiting : Now;
		// A moment at least, so that everything has been seen once.
		bLoaded = Now - Waiting > 2.0 && (FFReady::Missing(GetWorld()) == 0 || Now - Waiting > Patience);
		return false;
	}
	return true;
}

FFFWish AFFPlayerController::FromAct(double Seconds)
{
	const UFFLinkSubsystem* Game = Link();
	const FfFrame* Frame = Game ? Game->Frame() : nullptr;
	if (!Frame || Frame->state != FF_PLAYING || !IsLoaded())
	{
		// Real seconds, as a film counts only its pictures. A world that never comes must not keep the computer busy.
		if (FPlatformTime::Seconds() - GStartTime > 900.0)
		{
			UE_LOG(LogFFLink, Error, TEXT("No game to play in after a quarter of an hour."));
			UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
		}
		return {};
	}
	if (ActTime >= 5.0 * NextPicture + 1.0)
	{
		TakePicture();
	}
	if (ActTime >= Script.Seconds)
	{
		UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
		return {};
	}
	const double From = ActTime;
	ActTime += Seconds;
	return Script.Between(From, ActTime);
}

void AFFPlayerController::TakePicture()
{
	if (!Pictures.IsEmpty())
	{
		const FString File = Pictures / FString::Printf(TEXT("screens_%02d.png"), NextPicture);
		FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(File), true, false);
	}
	++NextPicture;
}

void AFFPlayerController::FollowWalk(double DeltaTime)
{
	FVector Feet, EyesOn;
	Walk.At(WalkTime, Feet, EyesOn);
	const FVector Eyes = Feet + FVector(0.0, 0.0, EyesUp);
	PutEyes(Eyes, (EyesOn - Eyes).Rotation());
	if (!IsLoaded())
	{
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
