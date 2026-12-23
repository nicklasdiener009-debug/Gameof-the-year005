#include "FFOthers.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFPlace.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const FLinearColor TeamColours[] = {{.55f, .09f, .06f}, {.05f, .16f, .45f}, {.06f, .30f, .08f}, {.55f, .38f, .03f}, {.25f, .06f, .35f}};

	const FLinearColor Plate(.045f, .045f, .05f);
	const FLinearColor Thing(.32f, .18f, .07f);

	const TCHAR* const Cylinder = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
	const TCHAR* const Sphere = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	const TCHAR* const Cube = TEXT("/Engine/BasicShapes/Cube.Cube");

	/// Degrees that the arms are raised to the front, left and right, after so many seconds of it.
	/// FF_CARRYING holds both out, gathering swings from high up.
	void Arms(uint32 Doing, double Seconds, bool bMoving, float& Left, float& Right)
	{
		const auto Swing = [Seconds](double PerSecond) { return float(FMath::Sin(Seconds * PerSecond * UE_TWO_PI)); };
		Left = Right = 0.f;
		switch (Doing)
		{
		case FF_BUILDING: Right = 60.f + 40.f * Swing(1.6); break;
		case FF_TAKING_AWAY: Left = Right = 70.f + 20.f * Swing(1.0); break;
		case FF_WORKING: Right = 70.f + 6.f * Swing(1.2); break;
		case FF_CARRYING: Left = Right = 80.f; break;
		case FF_GATHERING: Left = Right = 90.f + 60.f * Swing(1.2); break;
		case FF_CRAFTING: Left = 50.f + 15.f * Swing(2.0); Right = 50.f - 15.f * Swing(2.0); break;
		default:
			Right = bMoving ? 25.f * Swing(1.0) : 0.f;
			Left = -Right;
		}
	}
}

AFFOthers::AFFOthers()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFFOthers::BeginPlay()
{
	Super::BeginPlay();
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		Listening = Link->OnFrame.AddUObject(this, &AFFOthers::OnFrame);
	}
}

void AFFOthers::EndPlay(const EEndPlayReason::Type Why)
{
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Why);
}

USceneComponent* AFFOthers::Shape(int32 Index)
{
	while (Bodies.Num() <= Index)
	{
		USceneComponent* Body = NewObject<USceneComponent>(this);
		Body->SetupAttachment(RootComponent);
		Body->RegisterComponent();
		const auto Joint = [this](USceneComponent* On, const FVector& Place)
		{
			USceneComponent* Made = NewObject<USceneComponent>(this);
			Made->SetupAttachment(On);
			Made->SetRelativeLocation(Place);
			Made->RegisterComponent();
			return Made;
		};
		// The engine's shapes are a metre wide and high, around their middle.
		const auto Part = [this](USceneComponent* On, const TCHAR* Mesh, const FVector& Place, const FVector& Size)
		{
			UStaticMeshComponent* Made = NewObject<UStaticMeshComponent>(this);
			Made->SetupAttachment(On);
			Made->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
			Made->SetRelativeLocation(Place);
			Made->SetRelativeScale3D(Size);
			Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Made->RegisterComponent();
			return Made;
		};
		FOther Other;
		Part(Body, Cylinder, FVector(0, 0, 45), FVector(.3, .42, .9));
		Part(Body, Cylinder, FVector(0, 0, 115), FVector(.4, .5, .6));
		Other.Head = Joint(Body, FVector(0, 0, 162));
		Part(Other.Head.Get(), Sphere, FVector(0, 0, 3), FVector(.32, .32, .32));
		Part(Other.Head.Get(), Cube, FVector(18, 0, 3), FVector(.12, .08, .08));
		for (int32 Side = 0; Side < 2; ++Side)
		{
			Other.Arms[Side] = Joint(Body, FVector(0, Side ? 31 : -31, 138));
			Part(Other.Arms[Side].Get(), Cube, FVector(0, 0, -30), FVector(.11, .11, .62));
		}
		Other.Held = Part(Other.Arms[1].Get(), Cube, FVector(6, 0, -66), FVector(.16, .16, .16));
		// Head, chest, stomach, left arm, right arm, left leg, right leg, as in FfBody.worn.
		Other.Worn[0] = Part(Other.Head.Get(), Cylinder, FVector(0, 0, 17), FVector(.36, .36, .12));
		Other.Worn[1] = Part(Body, Cylinder, FVector(0, 0, 128), FVector(.45, .55, .34));
		Other.Worn[2] = Part(Body, Cylinder, FVector(0, 0, 98), FVector(.44, .54, .24));
		Other.Worn[3] = Part(Other.Arms[0].Get(), Cube, FVector(0, 0, -20), FVector(.15, .15, .34));
		Other.Worn[4] = Part(Other.Arms[1].Get(), Cube, FVector(0, 0, -20), FVector(.15, .15, .34));
		Other.Worn[5] = Part(Body, Cube, FVector(0, -11, 36), FVector(.34, .2, .5));
		Other.Worn[6] = Part(Body, Cube, FVector(0, 11, 36), FVector(.34, .2, .5));
		Bodies.Add(Body);
		Others.Add(Other);
	}
	return Bodies[Index];
}

void AFFOthers::OnFrame(const FfFrame& Frame)
{
	const int32 Count = int32(Frame.body_count);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FfBody& State = Frame.bodies[Index];
		USceneComponent* Body = Shape(Index);
		FOther& Other = Others[Index];
		Body->SetVisibility(true, true);
		Body->SetWorldLocationAndRotation(FFPlace::Vector(State.feet), FRotator(0, FFPlace::Yaw(State.turn), 0));
		if (Other.Team != State.team)
		{
			Other.Team = State.team;
			Paint(Body, Other, TeamColours[State.team % UE_ARRAY_COUNT(TeamColours)]);
		}
		Other.Head->SetRelativeRotation(FRotator(State.look_up, 0, 0));
		const double Seconds = (double(Frame.tick - State.doing_since) + Frame.tick_part) * 0.05;
		float Left, Right;
		Arms(State.doing, Seconds, State.moving != 0, Left, Right);
		Other.Arms[0]->SetRelativeRotation(FRotator(Left, 0, 0));
		Other.Arms[1]->SetRelativeRotation(FRotator(Right, 0, 0));
		Other.Held->SetVisibility(State.in_hand >= 0);
		for (int32 Place = 0; Place < 7; ++Place)
		{
			Other.Worn[Place]->SetVisibility(State.worn[Place] >= 0);
		}
	}
	for (int32 Index = Count; Index < Bodies.Num(); ++Index)
	{
		Bodies[Index]->SetVisibility(false, true);
	}
}

void AFFOthers::Paint(USceneComponent* Body, const FOther& Other, const FLinearColor& Team)
{
	TArray<USceneComponent*> All;
	Body->GetChildrenComponents(true, All);
	for (USceneComponent* Child : All)
	{
		UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Child);
		if (!Part)
		{
			continue;
		}
		bool bPlate = false;
		for (const TWeakObjectPtr<USceneComponent>& Worn : Other.Worn)
		{
			bPlate |= Worn.Get() == Part;
		}
		if (UMaterialInstanceDynamic* Colour = Part->CreateAndSetMaterialInstanceDynamic(0))
		{
			Colour->SetVectorParameterValue(TEXT("Color"), bPlate ? Plate : Part == Other.Held.Get() ? Thing : Team);
		}
	}
}
