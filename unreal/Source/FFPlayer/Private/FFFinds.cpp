#include "FFFinds.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFPlace.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const FLinearColor Dark(.045f, .045f, .05f);
	const FLinearColor Wood(.32f, .18f, .07f);
	// Nobody's, ours and another team's.
	const FLinearColor Held[] = {{1.f, .62f, .08f}, {.1f, .45f, 1.f}, {1.f, .05f, .02f}};

	const TCHAR* const Cylinder = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
	const TCHAR* const Sphere = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	const TCHAR* const Cube = TEXT("/Engine/BasicShapes/Cube.Cube");
}

AFFFinds::AFFFinds()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFFFinds::BeginPlay()
{
	Super::BeginPlay();
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		Listening = Link->OnFrame.AddUObject(this, &AFFFinds::OnFrame);
	}
}

void AFFFinds::EndPlay(const EEndPlayReason::Type Why)
{
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Why);
}

void AFFFinds::OnFrame(const FfFrame& Frame)
{
	const auto Make = [this](USceneComponent* On, const TCHAR* Mesh, const FVector& Place, const FVector& Size,
		const FRotator& Turn, const FLinearColor& Colour)
	{
		UStaticMeshComponent* Made = NewObject<UStaticMeshComponent>(this);
		Made->SetupAttachment(On);
		Made->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
		Made->SetRelativeLocationAndRotation(Place, Turn);
		Made->SetRelativeScale3D(Size);
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->RegisterComponent();
		if (UMaterialInstanceDynamic* Painted = Made->CreateAndSetMaterialInstanceDynamic(0))
		{
			Painted->SetVectorParameterValue(TEXT("Color"), Colour);
		}
		return Made;
	};
	const auto Group = [this](USceneComponent* On)
	{
		USceneComponent* Made = NewObject<USceneComponent>(this);
		Made->SetupAttachment(On);
		Made->RegisterComponent();
		return Made;
	};

	const int32 Count = int32(Frame.find_count);
	while (Finds.Num() < Count)
	{
		FFindShape Shape;
		USceneComponent* Root = Group(RootComponent);
		Shape.Root = Root;
		Shape.Column = Make(Root, Cylinder, FVector(0, 0, 3000), FVector(.35, .35, 60), FRotator::ZeroRotator, Held[0]);
		// By the place of the kind in the content: a chest, a star, wagons.
		USceneComponent* Chest = Group(Root);
		Make(Chest, Cube, FVector(0, 0, 40), FVector(1.4, .9, .8), FRotator::ZeroRotator, Wood);
		Make(Chest, Cylinder, FVector(0, 0, 80), FVector(.9, .9, 1.4), FRotator(90, 0, 0), Wood);
		Make(Chest, Cube, FVector(0, 0, 55), FVector(.14, .95, .9), FRotator::ZeroRotator, Held[0]);
		USceneComponent* Star = Group(Root);
		Make(Star, Sphere, FVector(0, 0, 50), FVector(1.5, 1.3, 1.1), FRotator(12, 30, 8), Dark);
		Make(Star, Cube, FVector(30, -20, 80), FVector(.8, .8, .8), FRotator(35, 20, 40), Dark);
		Make(Star, Sphere, FVector(-10, 15, 105), FVector(.45, .45, .45), FRotator::ZeroRotator, Held[0]);
		USceneComponent* Wagons = Group(Root);
		for (int32 Wagon = 0; Wagon < 2; ++Wagon)
		{
			const FVector At(Wagon ? -160 : 130, Wagon ? 90 : -60, 0);
			const FRotator Turn(0, Wagon ? 35 : -10, Wagon ? 14 : 0);
			Make(Wagons, Cube, At + FVector(0, 0, 80), FVector(2, 1.1, .6), Turn, Wood);
			for (int32 Side = -1; Side <= 1; Side += 2)
			{
				Make(Wagons, Cylinder, At + FVector(0, Side * 65, 45), FVector(.9, .9, .12), FRotator(0, 0, 90), Dark);
			}
		}
		Shape.Kinds[0] = Chest;
		Shape.Kinds[1] = Star;
		Shape.Kinds[2] = Wagons;
		Finds.Add(Shape);
	}
	for (int32 Index = 0; Index < Finds.Num(); ++Index)
	{
		FFindShape& Shape = Finds[Index];
		const bool bThere = Index < Count;
		Shape.Root->SetVisibility(bThere, true);
		if (!bThere)
		{
			continue;
		}
		const FfFind& Find = Frame.finds[Index];
		const FFPlace::Cm At = FFPlace::FromMillimetres(Find.pos.x, Find.pos.y, Find.pos.z);
		Shape.Root->SetWorldLocation(FVector(At.X, At.Y, At.Z));
		const uint32 Holder = Find.opened ? Find.opened : Find.holder;
		if (Shape.Holder != Holder)
		{
			Shape.Holder = Holder;
			UStaticMeshComponent* Column = Cast<UStaticMeshComponent>(Shape.Column.Get());
			if (UMaterialInstanceDynamic* Painted = Column ? Column->CreateAndSetMaterialInstanceDynamic(0) : nullptr)
			{
				Painted->SetVectorParameterValue(TEXT("Color"), Held[FMath::Min(Holder, 2u)]);
			}
		}
		// Thin while it is still to come.
		const bool bDown = Find.falls_in <= 0.f;
		Shape.Column->SetRelativeScale3D(bDown ? FVector(.35, .35, 60) : FVector(.12, .12, 60));
		for (int32 Kind = 0; Kind < 3; ++Kind)
		{
			Shape.Kinds[Kind]->SetVisibility(bDown && uint32(Kind) == Find.kind % 3, true);
		}
	}
}
