#include "FFAnimals.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFAnimalMoves.h"
#include "FFLibrary.h"
#include "FFLinkSubsystem.h"
#include "FFPlace.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

using FFAnimal::Kind;

namespace
{
	const FLinearColor Wool(.62f, .58f, .48f), Face(.06f, .045f, .035f), Feather(.75f, .74f, .70f), Beak(.75f, .28f, .02f), Fur(.14f, .08f, .035f), Hide(.32f, .17f, .06f), Antler(.45f, .36f, .24f);
	/// Further from the eyes than this, in centimetres, a yard stands still and unseen.
	constexpr double Seen = 9000.0;
}

struct AFFAnimals::FBeast
{
	USceneComponent* Root = nullptr;
	USceneComponent* Neck = nullptr;
	TArray<USceneComponent*> Legs;
	/// How high each leg began.
	TArray<double> Hips;
};

struct AFFAnimals::FWild
{
	FBeast Beast;
	FVector At = FVector::ZeroVector;
	double Walked = 0.0; // metres, for the legs
};

struct AFFAnimals::FYard
{
	Kind What = Kind::Sheep;
	FVector Middle;
	double Half = 0.0; // metres
	bool bShown = false;
	/// It belongs to a village or farmstead of the land, where nobody made the ground level.
	bool bOpen = false;
	TArray<FBeast> All;
};

struct AFFAnimals::FInside
{
	const void* Of = nullptr;
	bool bLearned = false;
	/// Whether the animals of the villages were put on their land.
	bool bSettled = false;
	TMap<int32, TPair<Kind, double>> Kinds; // machine id to its animals and half its side in metres
	TMap<uint32, FYard> Yards;              // by entity
	TMap<uint32, FWild> Wild;               // by the number of the animal
};

AFFAnimals::AFFAnimals()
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

void AFFAnimals::BeginPlay()
{
	Super::BeginPlay();
	In = MakeShared<FInside>();
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		Listening = Link->OnFrame.AddUObject(this, &AFFAnimals::OnFrame);
	}
}

void AFFAnimals::EndPlay(const EEndPlayReason::Type Why)
{
	if (UFFLinkSubsystem* Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr)
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Why);
}

/// What was built is only there for one frame, so it is heard here and not while drawing.
void AFFAnimals::OnFrame(const FfFrame& Frame)
{
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	if (In->Of != Link->Client())
	{
		for (TPair<uint32, FYard>& One : In->Yards)
		{
			Empty(One.Value);
		}
		In->Yards.Reset();
		for (TPair<uint32, FWild>& One : In->Wild)
		{
			Remove(One.Value.Beast);
		}
		In->Wild.Reset();
		In->Kinds.Reset();
		In->bLearned = false;
		In->bSettled = false;
		In->Of = Link->Client();
	}
	if (!In->bLearned && Link->Library().catalogue)
	{
		if (const FfCatalogue* All = Link->Library().catalogue(Link->Client()))
		{
			for (size_t I = 0; I < All->buildable_count; ++I)
			{
				const FfBuildable& Is = All->buildables[I];
				if (Is.list != FF_MACHINE)
				{
					continue;
				}
				const FString Key = UTF8_TO_TCHAR(Is.key);
				if (Key == TEXT("pasture")) { In->Kinds.Add(Is.id, {Kind::Sheep, Is.extent.x / 2000.0}); }
				if (Key == TEXT("goose_pen")) { In->Kinds.Add(Is.id, {Kind::Goose, Is.extent.x / 2000.0}); }
				if (Key == TEXT("kennel")) { In->Kinds.Add(Is.id, {Kind::Dog, Is.extent.x / 2000.0}); }
				In->bLearned = true;
			}
		}
	}
	if (!In->bSettled && Link->Library().catalogue && Link->Library().catalogue(Link->Client()))
	{
		In->bSettled = true;
		Settle();
	}
	for (size_t I = 0; I < Frame.gone_count; ++I)
	{
		if (FYard* Yard = In->Yards.Find(Frame.gone[I]))
		{
			Empty(*Yard);
			In->Yards.Remove(Frame.gone[I]);
		}
	}
	for (size_t I = 0; I < Frame.built_count; ++I)
	{
		const FfBuilt& Is = Frame.built[I];
		const TPair<Kind, double>* Has = Is.list == FF_MACHINE ? In->Kinds.Find(Is.id) : nullptr;
		if (!Has)
		{
			continue;
		}
		FYard& Yard = In->Yards.FindOrAdd(Is.entity);
		Yard.What = Has->Key;
		Yard.Half = Has->Value;
		const FFPlace::Cm At = FFPlace::FromMillimetres(Is.pos.x, Is.pos.y, Is.pos.z);
		Yard.Middle = FVector(At.X, At.Y, At.Z);
	}
}

/// The geese, sheep and dogs of the villages, the town and the farmsteads: everybody has the same, and they are nobody's.
void AFFAnimals::Settle()
{
	// Between the houses of `world/places_blocks.py`, and north of a farmstead of `world/small_places.py`, in metres.
	struct FPen { uint32 Where; Kind What; double East, North, Half; };
	static const FPen Pens[] = {
		{0, Kind::Goose, -14.0, 2.7, 2.2}, {0, Kind::Sheep, 14.4, 2.9, 3.2}, {0, Kind::Dog, 5.4, 14.6, 2.2},
		{1, Kind::Goose, -8.0, -4.0, 1.9}, {1, Kind::Dog, 0.0, 24.5, 2.2},
		{2, Kind::Sheep, 0.0, 18.5, 3.6}, {2, Kind::Goose, 18.0, 0.0, 2.6}, {2, Kind::Dog, 0.0, -17.0, 2.0}};
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	TArray<FfSettlement> Places;
	Places.SetNumZeroed(int32(Link->Library().settlements(Link->Client(), nullptr, 0)));
	Link->Library().settlements(Link->Client(), Places.GetData(), size_t(Places.Num()));
	// Above the number of anything that is built.
	uint32 Number = 0xF0000000u;
	for (const FfSettlement& Is : Places)
	{
		for (const FPen& Pen : Pens)
		{
			++Number;
			if (Pen.Where != Is.town)
			{
				continue;
			}
			FYard& Yard = In->Yards.FindOrAdd(Number);
			Yard.What = Pen.What;
			Yard.Half = Pen.Half;
			Yard.bOpen = true;
			const FFPlace::Cm At = FFPlace::FromMetres(Is.x / 1000.0 + Pen.East, 0.0, Is.z / 1000.0 + Pen.North);
			Yard.Middle = FVector(At.X, At.Y, 0.0);
		}
	}
}

USceneComponent* AFFAnimals::Joint(USceneComponent* On, const FVector& At)
{
	USceneComponent* Made = NewObject<USceneComponent>(this);
	Made->SetupAttachment(On);
	Made->SetRelativeLocation(At);
	Made->RegisterComponent();
	Parts.Add(Made);
	return Made;
}

void AFFAnimals::Shape(USceneComponent* On, UStaticMesh* Mesh, const FVector& At, const FVector& Size, const FLinearColor& Colour)
{
	UStaticMeshComponent* Made = NewObject<UStaticMeshComponent>(this);
	Made->SetStaticMesh(Mesh);
	Made->SetupAttachment(On);
	Made->SetRelativeLocation(At);
	// the basic shapes are 100 cm across
	Made->SetRelativeScale3D(Size / 100.0);
	Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Made->RegisterComponent();
	if (UMaterialInstanceDynamic* Paint = Made->CreateAndSetMaterialInstanceDynamic(0))
	{
		Paint->SetVectorParameterValue(TEXT("Color"), Colour);
	}
	Parts.Add(Made);
}

void AFFAnimals::Fill(FYard& Yard)
{
	// The drawn animals of the pack, in parts with their pivots at these joints (characters/person/src/gear/animals.py).
	// Without the pack, plain shapes stand for them.
	struct FBuild
	{
		const TCHAR* Name;
		const TCHAR* Fore;
		const TCHAR* Hind;
		FVector Neck, ForeHip, HindHip; // cm: ahead, to the side, up
	};
	static const FBuild Builds[] = {
		{TEXT("sheep"), TEXT("foreleg"), TEXT("hindleg"), {30.0, 0.0, 62.0}, {23.0, 11.0, 45.0}, {-26.0, 11.0, 45.0}},
		{TEXT("goose"), TEXT("leg"), nullptr, {16.0, 0.0, 37.6}, {-1.6, 6.0, 24.0}, {0.0, 0.0, 0.0}},
		{TEXT("dog"), TEXT("foreleg"), TEXT("hindleg"), {30.0, 0.0, 63.0}, {21.0, 11.0, 47.0}, {-30.0, 11.0, 47.0}},
	};
	const FBuild& Build = Builds[int32(Yard.What)];
	const auto Load = [&Build](const TCHAR* Part)
	{
		const FString Name = FString::Printf(TEXT("%s_%s"), Build.Name, Part);
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Made/People/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	};
	UStaticMesh* Body = Load(TEXT("body"));
	UStaticMesh* Front = Load(TEXT("neck"));
	UStaticMesh* Fore = Load(Build.Fore);
	UStaticMesh* Hind = Build.Hind ? Load(Build.Hind) : nullptr;
	const bool bDrawn = Body && Front && Fore && (Hind || !Build.Hind);
	const auto Put = [this](USceneComponent* On, UStaticMesh* Mesh)
	{
		UStaticMeshComponent* Made = NewObject<UStaticMeshComponent>(this);
		Made->SetStaticMesh(Mesh);
		Made->SetupAttachment(On);
		// Our models face the way Unreal's Y goes.
		Made->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->RegisterComponent();
		Parts.Add(Made);
	};
	for (int32 Index = 0; Index < FFAnimal::Of(Yard.What).Count; ++Index)
	{
		FBeast Beast;
		Beast.Root = Joint(RootComponent, Yard.Middle);
		// Legs: how high the hip is, how far the legs stand apart and along, how thick.
		const auto Legs = [&](int32 Pairs, double Hip, double Along, double Apart, double Thick, const FLinearColor& Colour)
		{
			for (int32 Leg = 0; Leg < Pairs * 2; ++Leg)
			{
				const double Forward = Pairs == 1 ? 0.0 : Leg < 2 ? Along : -Along;
				USceneComponent* Made = Joint(Beast.Root, FVector(Forward, Leg % 2 ? Apart : -Apart, Hip));
				Shape(Made, Cylinder, FVector(0.0, 0.0, -Hip / 2.0), FVector(Thick, Thick, Hip), Colour);
				Beast.Legs.Add(Made);
			}
		};
		if (bDrawn)
		{
			Put(Beast.Root, Body);
			Beast.Neck = Joint(Beast.Root, Build.Neck);
			Put(Beast.Neck, Front);
			// Left and right of the front, then of the back.
			for (int32 Leg = 0; Leg < (Hind ? 4 : 2); ++Leg)
			{
				const FVector& Hip = Leg < 2 ? Build.ForeHip : Build.HindHip;
				Beast.Legs.Add(Joint(Beast.Root, FVector(Hip.X, Leg % 2 ? Hip.Y : -Hip.Y, Hip.Z)));
				Put(Beast.Legs.Last(), Leg < 2 ? Fore : Hind);
			}
		}
		else switch (Yard.What)
		{
		case Kind::Sheep:
			Shape(Beast.Root, Ball, FVector(0.0, 0.0, 62.0), FVector(105.0, 62.0, 62.0), Wool);
			Beast.Neck = Joint(Beast.Root, FVector(40.0, 0.0, 70.0));
			Shape(Beast.Neck, Ball, FVector(26.0, 0.0, 6.0), FVector(32.0, 20.0, 22.0), Face);
			Legs(2, 42.0, 28.0, 18.0, 9.0, Face);
			break;
		case Kind::Goose:
			Shape(Beast.Root, Ball, FVector(0.0, 0.0, 34.0), FVector(52.0, 26.0, 28.0), Feather);
			Beast.Neck = Joint(Beast.Root, FVector(20.0, 0.0, 38.0));
			Shape(Beast.Neck, Cylinder, FVector(3.0, 0.0, 16.0), FVector(8.0, 8.0, 34.0), Feather);
			Shape(Beast.Neck, Ball, FVector(6.0, 0.0, 34.0), FVector(15.0, 11.0, 11.0), Feather);
			Shape(Beast.Neck, Box, FVector(16.0, 0.0, 33.0), FVector(10.0, 5.0, 4.0), Beak);
			Legs(1, 22.0, 0.0, 7.0, 4.0, Beak);
			break;
		case Kind::Dog:
			Shape(Beast.Root, Box, FVector(0.0, 0.0, 50.0), FVector(68.0, 26.0, 28.0), Fur);
			Shape(Beast.Root, Box, FVector(-44.0, 0.0, 66.0), FVector(8.0, 7.0, 30.0), Fur);
			Beast.Neck = Joint(Beast.Root, FVector(32.0, 0.0, 58.0));
			Shape(Beast.Neck, Box, FVector(10.0, 0.0, 14.0), FVector(24.0, 20.0, 20.0), Fur);
			Shape(Beast.Neck, Box, FVector(26.0, 0.0, 11.0), FVector(14.0, 10.0, 9.0), Face);
			Legs(2, 38.0, 25.0, 9.0, 8.0, Fur);
			break;
		}
		Yard.All.Add(MoveTemp(Beast));
	}
}

/// A deer (0), boar (1) or hare (2) of the wild.
void AFFAnimals::FillWild(FBeast& Beast, uint32 What)
{
	Beast.Root = Joint(RootComponent, FVector::ZeroVector);
	const auto Legs = [&](double Hip, double Along, double Apart, double Thick, const FLinearColor& Colour)
	{
		for (int32 Leg = 0; Leg < 4; ++Leg)
		{
			USceneComponent* Made = Joint(Beast.Root, FVector(Leg < 2 ? Along : -Along, Leg % 2 ? Apart : -Apart, Hip));
			Shape(Made, Cylinder, FVector(0.0, 0.0, -Hip / 2.0), FVector(Thick, Thick, Hip), Colour);
			Beast.Legs.Add(Made);
		}
	};
	switch (What)
	{
	case 0:
		Shape(Beast.Root, Ball, FVector(0.0, 0.0, 100.0), FVector(125.0, 45.0, 55.0), Hide);
		Beast.Neck = Joint(Beast.Root, FVector(48.0, 0.0, 110.0));
		Shape(Beast.Neck, Box, FVector(14.0, 0.0, 22.0), FVector(16.0, 16.0, 55.0), Hide);
		Shape(Beast.Neck, Ball, FVector(26.0, 0.0, 50.0), FVector(36.0, 18.0, 20.0), Hide);
		Shape(Beast.Neck, Box, FVector(18.0, -9.0, 70.0), FVector(4.0, 4.0, 30.0), Antler);
		Shape(Beast.Neck, Box, FVector(18.0, 9.0, 70.0), FVector(4.0, 4.0, 30.0), Antler);
		Legs(80.0, 38.0, 13.0, 9.0, Hide);
		break;
	case 1:
		Shape(Beast.Root, Ball, FVector(0.0, 0.0, 58.0), FVector(120.0, 62.0, 66.0), Fur);
		Beast.Neck = Joint(Beast.Root, FVector(48.0, 0.0, 62.0));
		Shape(Beast.Neck, Ball, FVector(18.0, 0.0, -4.0), FVector(48.0, 34.0, 34.0), Fur);
		Shape(Beast.Neck, Box, FVector(42.0, 0.0, -10.0), FVector(16.0, 14.0, 12.0), Face);
		Legs(34.0, 36.0, 18.0, 12.0, Face);
		break;
	default:
		Shape(Beast.Root, Ball, FVector(0.0, 0.0, 22.0), FVector(38.0, 20.0, 24.0), Antler);
		Beast.Neck = Joint(Beast.Root, FVector(14.0, 0.0, 28.0));
		Shape(Beast.Neck, Ball, FVector(8.0, 0.0, 6.0), FVector(16.0, 13.0, 13.0), Antler);
		Shape(Beast.Neck, Box, FVector(4.0, -4.0, 20.0), FVector(3.0, 4.0, 18.0), Antler);
		Shape(Beast.Neck, Box, FVector(4.0, 4.0, 20.0), FVector(3.0, 4.0, 18.0), Antler);
		Legs(14.0, 11.0, 7.0, 5.0, Antler);
		break;
	}
}

/// The game is where the server says it is.
void AFFAnimals::DrawWild(const FfFrame& Frame)
{
	TSet<uint32> There;
	for (size_t I = 0; I < Frame.animal_count; ++I)
	{
		const FfAnimal& Is = Frame.animals[I];
		There.Add(Is.id);
		FWild& One = In->Wild.FindOrAdd(Is.id);
		const FFPlace::Cm Cm = FFPlace::FromMetres(Is.feet.x, Is.feet.y, Is.feet.z);
		const FVector At(Cm.X, Cm.Y, Cm.Z);
		if (!One.Beast.Root)
		{
			FillWild(One.Beast, Is.kind);
			One.At = At;
		}
		const double Moved = FVector::Dist2D(At, One.At);
		One.At = At;
		One.Walked += Moved / 100.0;
		One.Beast.Root->SetWorldLocationAndRotation(At, FRotator(0.0, FFPlace::Yaw(Is.heading), 0.0));
		const double Swing = Moved > 0.1 ? 28.0 * FMath::Sin(One.Walked / 0.7 * UE_PI) : 0.0;
		for (int32 Leg = 0; Leg < One.Beast.Legs.Num(); ++Leg)
		{
			One.Beast.Legs[Leg]->SetRelativeRotation(FRotator(Leg == 0 || Leg == 3 ? Swing : -Swing, 0.0, 0.0));
		}
	}
	for (auto One = In->Wild.CreateIterator(); One; ++One)
	{
		if (!There.Contains(One.Key()))
		{
			Remove(One.Value().Beast);
			One.RemoveCurrent();
		}
	}
}

void AFFAnimals::Remove(const FBeast& Beast)
{
	TArray<USceneComponent*> Children;
	Beast.Root->GetChildrenComponents(true, Children);
	Children.Add(Beast.Root);
	for (USceneComponent* One : Children)
	{
		Parts.RemoveSwap(One);
		One->DestroyComponent();
	}
}

void AFFAnimals::Empty(FYard& Yard)
{
	for (const FBeast& Beast : Yard.All)
	{
		Remove(Beast);
	}
	Yard.All.Reset();
}

void AFFAnimals::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const FfFrame* Frame = Link ? Link->Frame() : nullptr;
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Frame)
	{
		return;
	}
	DrawWild(*Frame);
	const double Time = (double(Frame->tick) + Frame->tick_part) * 0.05;
	for (TPair<uint32, FYard>& One : In->Yards)
	{
		FYard& Yard = One.Value;
		const bool bNear = !Camera || FVector::DistSquared2D(Camera->GetCameraLocation(), Yard.Middle) < Seen * Seen;
		if (bNear && Yard.All.IsEmpty())
		{
			Fill(Yard);
			Yard.bShown = true;
		}
		if (Yard.bShown != bNear)
		{
			Yard.bShown = bNear;
			for (const FBeast& Beast : Yard.All)
			{
				Beast.Root->SetVisibility(bNear, true);
			}
		}
		if (!bNear)
		{
			continue;
		}
		for (int32 Index = 0; Index < Yard.All.Num(); ++Index)
		{
			FBeast& Beast = Yard.All[Index];
			const FFAnimal::Pose Is = FFAnimal::At(Yard.What, One.Key, Index, Yard.Half, Time);
			// How high the legs begin, in metres, of each kind.
			const double Hip = Yard.What == Kind::Goose ? 0.24 : Yard.What == Kind::Dog ? 0.47 : 0.45;
			const FFAnimal::Limbs Limbs = FFAnimal::Move(Yard.What, Index, Is, Hip, Time);
			// Unreal: X north, Y east, yaw clockwise from north.
			FVector Stands = Yard.Middle + FVector(Is.North * 100.0, Is.East * 100.0, Limbs.Bob * 100.0);
			if (Yard.bOpen)
			{
				Stands.Z += Link->Library().height(Link->Client(), FMath::RoundToInt32(Stands.Y * 10.0), FMath::RoundToInt32(Stands.X * 10.0)) / 10.0;
			}
			Beast.Root->SetWorldLocationAndRotation(Stands,
				FRotator(0.0, FMath::RadiansToDegrees(Is.Heading), Limbs.Roll));
			for (int32 Leg = 0; Leg < Beast.Legs.Num(); ++Leg)
			{
				USceneComponent* Hinge = Beast.Legs[Leg];
				const FVector At = Hinge->GetRelativeLocation();
				if (Beast.Hips.Num() <= Leg)
				{
					Beast.Hips.Add(At.Z);
				}
				Hinge->SetRelativeLocationAndRotation(FVector(At.X, At.Y, Beast.Hips[Leg] + Limbs.Lift[Leg] * 100.0),
					FRotator(Limbs.Swing[Leg], 0.0, 0.0));
			}
			Beast.Neck->SetRelativeRotation(FRotator(-Limbs.NeckDown, Limbs.NeckTurn, 0.0));
		}
	}
}
