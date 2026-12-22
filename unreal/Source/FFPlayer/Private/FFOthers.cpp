#include "FFOthers.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFPlace.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const FLinearColor TeamColours[] = {{.55f, .09f, .06f}, {.05f, .16f, .45f}, {.06f, .30f, .08f}, {.55f, .38f, .03f}, {.25f, .06f, .35f}};

	/// The engine's shapes are a metre wide and high, around their middle.
	struct FPiece
	{
		const TCHAR* Mesh;
		FVector Place;
		FVector Size;
	};
	const FPiece Pieces[] = {
		{TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), FVector(0, 0, 75), FVector(.55, .55, 1.5)},
		{TEXT("/Engine/BasicShapes/Sphere.Sphere"), FVector(0, 0, 165), FVector(.32, .32, .32)},
		{TEXT("/Engine/BasicShapes/Cube.Cube"), FVector(18, 0, 165), FVector(.12, .08, .08)},
	};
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

USceneComponent* AFFOthers::Shape(int32 Index, uint32 Team)
{
	while (Bodies.Num() <= Index)
	{
		USceneComponent* Body = NewObject<USceneComponent>(this);
		Body->SetupAttachment(RootComponent);
		Body->RegisterComponent();
		for (const FPiece& Piece : Pieces)
		{
			UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
			Part->SetupAttachment(Body);
			Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Piece.Mesh));
			Part->SetRelativeLocation(Piece.Place);
			Part->SetRelativeScale3D(Piece.Size);
			Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Part->RegisterComponent();
		}
		Bodies.Add(Body);
		Teams.Add(MAX_uint32);
	}
	USceneComponent* Body = Bodies[Index];
	if (Teams[Index] != Team)
	{
		Teams[Index] = Team;
		for (USceneComponent* Child : Body->GetAttachChildren())
		{
			if (UStaticMeshComponent* Part = Cast<UStaticMeshComponent>(Child))
			{
				UMaterialInstanceDynamic* Colour = Part->CreateAndSetMaterialInstanceDynamic(0);
				if (Colour)
				{
					Colour->SetVectorParameterValue(TEXT("Color"), TeamColours[Team % UE_ARRAY_COUNT(TeamColours)]);
				}
			}
		}
	}
	return Body;
}

void AFFOthers::OnFrame(const FfFrame& Frame)
{
	const int32 Count = int32(Frame.body_count);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FfBody& Other = Frame.bodies[Index];
		USceneComponent* Body = Shape(Index, Other.team);
		Body->SetVisibility(true, true);
		Body->SetWorldLocationAndRotation(FFPlace::Vector(Other.feet), FRotator(0, FFPlace::Yaw(Other.turn), 0));
	}
	for (int32 Index = Count; Index < Bodies.Num(); ++Index)
	{
		Bodies[Index]->SetVisibility(false, true);
	}
}
