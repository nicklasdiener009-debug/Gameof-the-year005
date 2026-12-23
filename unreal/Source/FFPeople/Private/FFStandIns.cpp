#include "FFStandIns.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFLibrary.h"
#include "FFLinkSubsystem.h"
#include "FFPlace.h"
#include "UObject/ConstructorHelpers.h"

// 1 as soon as ff_client.h has FfFrame.fights (protocol 18). Until then nobody has a sword.
#define FF_FIGHTS_THERE 0

namespace
{
	// Centimetres. The arm and blade are where the fight rules have them.
	constexpr double Shoulder = 140.0, Arm = 47.0, Blade = 95.0;
}

AFFStandIns::AFFStandIns()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> B(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Box = B.Object;
}

void AFFStandIns::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	int32 Shown = 0;
#if FF_FIGHTS_THERE
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const FfFrame* Frame = Link ? Link->Frame() : nullptr;
	const size_t Count = Frame && Frame->state == FF_PLAYING ? Frame->fights->sword_count : 0;
	for (size_t I = 0; I < Count; ++I)
	{
		const FfSword& Is = Frame->fights->swords[I];
		if (Is.doing == FF_LIES)
		{
			continue;
		}
		if (Shown >= Blades.Num())
		{
			UStaticMeshComponent* Made = NewObject<UStaticMeshComponent>(this);
			Made->SetStaticMesh(Box);
			Made->SetupAttachment(RootComponent);
			// the basic shapes are 100 cm across
			Made->SetRelativeScale3D(FVector(Blade, 5.0, 1.5) / 100.0);
			Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Made->RegisterComponent();
			Blades.Add(Made);
		}
		UStaticMeshComponent* Sword = Blades[Shown++];
		const FRotator Body(0.0, Is.turn, 0.0);
		const FVector Hand = FVector(0.0, 0.0, Shoulder + Is.lift * 100.0)
			+ FRotator(0.45 * Is.pitch - 32.0, 0.62 * Is.yaw, 0.0).Vector() * (Arm + Is.reach * 100.0);
		const FRotator Points(Is.pitch, Is.yaw, 0.0);
		Sword->SetVisibility(true);
		Sword->SetWorldLocationAndRotation(
			FFPlace::Vector(Is.feet) + Body.RotateVector(Hand + Points.Vector() * (Blade / 2.0)),
			FRotator(Is.pitch, Is.turn + Is.yaw, 0.0));
	}
#endif
	for (int32 I = Shown; I < Blades.Num(); ++I)
	{
		Blades[I]->SetVisibility(false);
	}
}
