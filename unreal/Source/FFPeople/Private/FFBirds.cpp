#include "FFBirds.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFFlocks.h"
#include "FFLibrary.h"
#include "FFLinkSubsystem.h"
#include "FFPlace.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	/// How near somebody may come to crows, and how far one must be before they sit there again, in metres.
	constexpr double Wary = 15.0, Trusts = 70.0;
	/// So many squares to each side are looked at, and further than this, in metres, nobody makes out a small bird.
	constexpr int32 Squares = 1;
	constexpr double BirdsSeen = 170.0;
	/// Geese are seen from further off.
	constexpr int32 GeeseSquares = 3;
}

AFFBirds::AFFBirds()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Ball(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Box(TEXT("/Engine/BasicShapes/Cube.Cube"));
	// Dark bodies, dark wings, light bodies, light wings.
	for (int32 I = 0; I < 4; ++I)
	{
		UInstancedStaticMeshComponent* Made = CreateDefaultSubobject<UInstancedStaticMeshComponent>(*FString::Printf(TEXT("Birds%d"), I));
		Made->SetupAttachment(RootComponent);
		Made->SetStaticMesh(I % 2 ? Box.Object : Ball.Object);
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->SetCanEverAffectNavigation(false);
		Made->SetCastShadow(false);
		Shapes.Add(Made);
	}
}

void AFFBirds::BeginPlay()
{
	Super::BeginPlay();
	UMaterialInterface* Feather = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Made/People/M_feather.M_feather"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	for (int32 I = 0; I < Shapes.Num(); ++I)
	{
		if (UMaterialInstanceDynamic* Paint = Feather ? Shapes[I]->CreateDynamicMaterialInstance(0, Feather) : nullptr)
		{
			Paint->SetVectorParameterValue(TEXT("Colour"), I < 2 ? FLinearColor(.018f, .016f, .02f) : FLinearColor(.36f, .32f, .27f));
		}
	}
}

void AFFBirds::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const FfFrame* Frame = Link ? Link->Frame() : nullptr;
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FfWeather* Sky = Link ? Link->Weather() : nullptr;
	for (TArray<FTransform>& One : Places)
	{
		One.Reset();
	}
	if (Frame && Camera && Link->Client())
	{
		if (Of != Link->Client())
		{
			Of = Link->Client();
			Frights.Reset();
		}
		const double Time = (double(Frame->tick) + Frame->tick_part) * 0.05;
		const bool bAway = Sky && (Sky->night > 0.5f || Sky->rain > 0.6f);
		const FVector Eyes = Camera->GetCameraLocation();
		// Unreal: X north, Y east.
		const double EyesEast = Eyes.Y / 100.0, EyesNorth = Eyes.X / 100.0;
		const FIntPoint Mine(FMath::FloorToInt32(EyesEast / FFFlock::Square), FMath::FloorToInt32(EyesNorth / FFFlock::Square));
		const auto Height = [Link](double East, double North)
		{
			return Link->Library().height(Link->Client(), FMath::RoundToInt32(East * 1000.0), FMath::RoundToInt32(North * 1000.0)) / 1000.0;
		};
		for (int32 E = -GeeseSquares; E <= GeeseSquares; ++E)
		{
			for (int32 N = -GeeseSquares; N <= GeeseSquares; ++N)
			{
				const FIntPoint At = Mine + FIntPoint(E, N);
				const FFFlock::Kind What = FFFlock::Of(At.X, At.Y, bAway);
				const bool bGeese = What == FFFlock::Kind::Geese;
				if (What == FFFlock::Kind::None || (!bGeese && FMath::Max(FMath::Abs(E), FMath::Abs(N)) > Squares))
				{
					continue;
				}
				const uint32 Flock = FFFlock::Name(At.X, At.Y);
				if (bGeese && FFFlock::GeeseAlong(Flock, Time) > FFFlock::GeeseFar)
				{
					continue;
				}
				const double East = (At.X + 0.5) * FFFlock::Square, North = (At.Y + 0.5) * FFFlock::Square;
				const double Off = FMath::Sqrt(FMath::Square(East - EyesEast) + FMath::Square(North - EyesNorth));
				double Gone = -1.0, Way = 0.0;
				if (What == FFFlock::Kind::Crows)
				{
					FFright* Fright = Frights.Find(At);
					if (!Fright && Off < Wary)
					{
						Fright = &Frights.Add(At, {Time, FMath::Atan2(East - EyesEast, North - EyesNorth)});
					}
					if (Fright)
					{
						Gone = Time - Fright->When;
						Way = Fright->Way;
						if (Gone > FFFlock::Fled)
						{
							if (Gone > 90.0 && Off > Trusts)
							{
								Frights.Remove(At);
							}
							continue;
						}
					}
				}
				const double Floor = Height(East, North);
				const double Half = FFFlock::Wide(What) * 100.0;
				const int32 Colour = What == FFFlock::Kind::Crows ? 0 : 2;
				for (int32 Index = 0; Index < FFFlock::Count(What, Flock); ++Index)
				{
					const FFFlock::Pose Is = FFFlock::At(What, Flock, Index, Time, Gone, Way);
					const double X = East + Is.East, Z = North + Is.North;
					if (!bGeese && FMath::Square(X - EyesEast) + FMath::Square(Z - EyesNorth) > BirdsSeen * BirdsSeen)
					{
						continue;
					}
					// Crows walk on the ground under each of them; the others fly above the middle's.
					const double Under = What == FFFlock::Kind::Crows ? FMath::Lerp(Height(X, Z), Floor, FFAnimal::Smooth(0.0, 6.0, Is.Up)) : Floor;
					const FFPlace::Cm Cm = FFPlace::FromMetres(X, Under + Is.Up, Z);
					const FVector Middle(Cm.X, Cm.Y, Cm.Z + (Is.bFolded ? Half * 0.3 : 0.0));
					const FRotator Turn(FMath::RadiansToDegrees(Is.Climb), FMath::RadiansToDegrees(Is.Heading), 0.0);
					// The engine's shapes are 100 cm across.
					Places[Colour].Emplace(Turn, Middle, FVector(Half * 1.1, Half * 0.34, Half * 0.34) / 100.0);
					if (Is.bFolded)
					{
						Places[Colour].Emplace(Turn, Middle + Turn.RotateVector(FVector(Half * 0.5, 0.0, Half * 0.2)), FVector(Half * 0.36, Half * 0.26, Half * 0.26) / 100.0);
						continue;
					}
					for (const double Side : {-1.0, 1.0})
					{
						const FRotator Beat(0.0, 0.0, -Side * FMath::RadiansToDegrees(Is.Wing));
						const FQuat Wing = Turn.Quaternion() * Beat.Quaternion();
						Places[Colour + 1].Emplace(Wing, Middle + Wing.RotateVector(FVector(0.0, Side * Half * 0.55, 0.0)), FVector(Half * 0.42, Half * 0.95, Half * 0.03) / 100.0);
					}
				}
			}
		}
	}
	for (int32 I = 0; I < Shapes.Num(); ++I)
	{
		if (Shapes[I]->GetInstanceCount() == Places[I].Num())
		{
			if (Places[I].Num())
			{
				Shapes[I]->BatchUpdateInstancesTransforms(0, Places[I], true, true, true);
			}
			continue;
		}
		Shapes[I]->ClearInstances();
		if (Places[I].Num())
		{
			Shapes[I]->AddInstances(Places[I], false, true);
		}
	}
}
