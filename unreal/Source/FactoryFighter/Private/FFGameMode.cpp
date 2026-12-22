#include "FFGameMode.h"

#include "Engine/World.h"
#include "FFBody.h"
#include "FFKeys.h"
#include "FFMenus.h"
#include "FFPlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AFFGameMode::AFFGameMode()
{
	DefaultPawnClass = AFFBody::StaticClass();
	PlayerControllerClass = AFFPlayerController::StaticClass();
}

void AFFGameMode::StartPlay()
{
	FString Folder;
	const bool bStage = FParse::Value(FCommandLine::Get(), TEXT("FFStage="), Folder)
		|| FParse::Param(FCommandLine::Get(), TEXT("FFBare"));
	for (const FSoftClassPath& Part : bStage ? StageParts : Parts)
	{
		if (UClass* Class = Part.TryLoadClass<AActor>())
		{
			GetWorld()->SpawnActor<AActor>(Class);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("No such part: %s"), *Part.ToString());
		}
	}
	Super::StartPlay();
	AFFMenus* Menus = AFFMenus::Of(GetWorld());
	AFFPlayerController* Player = Cast<AFFPlayerController>(GetWorld()->GetFirstPlayerController());
	if (Menus && Player)
	{
		Connect(*Menus, *Player);
	}
}

void AFFGameMode::Connect(AFFMenus& Menus, AFFPlayerController& Player)
{
	// While a screen is open the mouse is its own, and the body stands still.
	Menus.OnOpen.AddWeakLambda(&Player, [&Player](bool bOpen) { Player.SetInControl(!bOpen); });
	Player.OnScreenWanted.AddWeakLambda(&Menus, [&Menus](const TCHAR* Screen) { Menus.Show(Screen); });

	const FFFLooking& Looking = Player.HowLooking();
	FFFMenusSettings Settings;
	Settings.View = Looking.View;
	Settings.Mouse = Looking.Mouse;
	Settings.UpsideDown = Looking.bUpsideDown;
	Settings.Keys = FFKeys::Labels();
	Menus.SetSettings(Settings);
	Menus.OnSettings.AddWeakLambda(&Player, [&Player](const FFFMenusSettings& New)
	{
		FFFLooking Now = Player.HowLooking();
		Now.View = New.View.Get(Now.View);
		Now.Mouse = New.Mouse.Get(Now.Mouse);
		Now.bUpsideDown = New.UpsideDown.Get(Now.bUpsideDown);
		Player.SetLooking(Now);
	});
	Menus.OnLeave.AddWeakLambda(&Player, [&Player]
	{
		UKismetSystemLibrary::QuitGame(&Player, &Player, EQuitPreference::Quit, false);
	});
}
