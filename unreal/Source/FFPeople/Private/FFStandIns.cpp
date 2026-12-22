#include "FFStandIns.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFLibrary.h"
#include "FFLinkSubsystem.h"
#include "FFPlace.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

// 1 as soon as ff_client.h has FfFrame.fights (protocol 18). Until then nothing is drawn.
#define FF_FIGHTS_THERE 0

namespace
{
	// Where the rules have the hand and the blade, in centimetres: the arm starts at the shoulder.
	constexpr double Shoulder = 140.0, Arm = 47.0, Blade = 95.0;
	const FLinearColor Teams[] = {{0.55f, 0.12f, 0.08f}, {0.08f, 0.18f, 0.5f}, {0.12f, 0.35f, 0.1f}, {0.55f, 0.4f, 0.05f}, {0.3f, 0.1f, 0.4f}};
}

AFFStandIns::AFFStandIns()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> C(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> S(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> B(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Cylinder = C.Object;
	Ball = S.Object;
	Box = B.Object;
}

int32 AFFStandIns::Make()
{
	USceneComponent* Stands = NewObject<USceneComponent>(this);
	Stands->SetupAttachment(RootComponent);
	Stands->RegisterComponent();
	Parts.Add(Stands);
	const auto Part = [this, Stands](UStaticMesh* Mesh, const FVector& At, const FVector& Size)
	{
		UStaticMeshComponent* Made = NewObject<UStaticMeshComponent>(this);
		Made->SetStaticMesh(Mesh);
		Made->SetupAttachment(Stands);
		Made->SetRelativeLocation(At);
		// the basic shapes are 100 cm across
		Made->SetRelativeScale3D(Size / 100.0);
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->RegisterComponent();
		Parts.Add(Made);
		return Made;
	};
	UStaticMeshComponent* Body = Part(Cylinder, FVector(0.0, 0.0, 77.0), FVector(42.0, 46.0, 154.0));
	UStaticMeshComponent* Head = Part(Ball, FVector(0.0, 0.0, 170.0), FVector(26.0, 26.0, 28.0));
	UStaticMeshComponent* Sword = Part(Box, FVector::ZeroVector, FVector(Blade, 5.0, 1.5));
	return Shown.Add({Stands, Body, Head, Sword});
}

void AFFStandIns::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	size_t Count = 0;
#if FF_FIGHTS_THERE
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const FfFrame* Frame = Link ? Link->Frame() : nullptr;
	if (Frame && Frame->state == FF_PLAYING)
	{
		Count = Frame->fights->sword_count;
	}
	for (size_t I = 0; I < Count; ++I)
	{
		const FfSword& Is = Frame->fights->swords[I];
		if (int32(I) >= Shown.Num())
		{
			Make();
		}
		const FOne& One = Shown[I];
		const bool bLies = Is.doing == FF_LIES;
		const double Lean = bLies ? 85.0 : Is.doing == FF_REELS ? 14.0 : 0.0;
		One.Root->SetVisibility(true, true);
		One.Root->SetWorldLocationAndRotation(FFPlace::Vector(Is.feet), FRotator(0.0, Is.turn, 0.0));
		// Leaning back, about the feet.
		const FRotator Back(Lean, 0.0, 0.0);
		One.Body->SetRelativeLocationAndRotation(Back.RotateVector(FVector(0.0, 0.0, 77.0)), Back);
		One.Head->SetRelativeLocation(Back.RotateVector(FVector(0.0, 0.0, 170.0)));
		// The own eyes are inside the own head.
		One.Body->SetVisibility(!Is.own);
		One.Head->SetVisibility(!Is.own);
		One.Blade->SetVisibility(!bLies);
		const FRotator Points(Is.pitch, Is.yaw, 0.0);
		const FVector From = FVector(0.0, 0.0, Shoulder + Is.lift * 100.0)
			+ FRotator(0.45 * Is.pitch - 32.0, 0.62 * Is.yaw, 0.0).Vector() * (Arm + Is.reach * 100.0);
		One.Blade->SetRelativeLocationAndRotation(From + Points.Vector() * (Blade / 2.0), Points);
		if (One.Body->GetNumMaterials() > 0)
		{
			UMaterialInstanceDynamic* Paint = One.Body->CreateAndSetMaterialInstanceDynamic(0);
			if (Paint)
			{
				Paint->SetVectorParameterValue(TEXT("Color"), Teams[Is.team % UE_ARRAY_COUNT(Teams)]);
			}
		}
	}
#endif
	for (int32 I = int32(Count); I < Shown.Num(); ++I)
	{
		Shown[I].Root->SetVisibility(false, true);
	}
}
