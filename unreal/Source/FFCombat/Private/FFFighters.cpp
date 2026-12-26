#include "FFFighters.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FFFighterBody.h"
#include "FFReady.h"
#include "FFReplay.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/PhysicsAsset.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFFighters, Log, All);

using namespace FFFight;

namespace
{
	const TCHAR* const Suits[2] = {TEXT("plate"), TEXT("leather")};
	const TCHAR* const Made = TEXT("/Game/Made/Fighters/");
	/// Seconds that Unreal may take to prepare shaders and models.
	constexpr double Patience = 900.0;
	constexpr int32 MostSparks = 160;

	template <class T> T* Asset(const FString& Name) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s%s.%s"), Made, *Name, *Name)); }
}

struct AFFFighters::FInside
{
	struct FFighter
	{
		TUniquePtr<Shown> Is;
		TArray<FTransform> Pose, Before;
		FTransform Stands, StoodBefore;
		bool bFallen = false;
	};
	/// Each fighter's own; the bodies keep pointing at it, so it never moves.
	FFFFighterSuit Suits[2];
	FFighter Fighters[2];
	Replay Duel;
	size_t Event = 0;
};

AFFFighters::AFFFighters()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFFFighters::BeginPlay()
{
	Super::BeginPlay();
	if (!FParse::Param(FCommandLine::Get(), TEXT("FFDuel")))
	{
		SetActorTickEnabled(false);
		return;
	}
	Asked = FPlatformTime::Seconds();
	if (!Build())
	{
		UE_LOG(LogFFFighters, Error, TEXT("No fighters: run unreal/make.py models assets with the pack `fighters`"));
		SetActorTickEnabled(false);
		UKismetSystemLibrary::QuitGame(this, GetWorld()->GetFirstPlayerController(), EQuitPreference::Quit, false);
		return;
	}
	Advance(1.0);
	Draw(1.f / 60.f);
	Look(0.f);
}

bool AFFFighters::Build()
{
	In = MakeShared<FInside>();
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("Data/duel.txt"))) || !In->Duel.Read(TCHAR_TO_UTF8(*Text)))
	{
		return false;
	}
	const auto Add = [this](USceneComponent* Part)
	{
		Part->SetupAttachment(RootComponent);
		Part->RegisterComponent();
		AddInstanceComponent(Part);
	};

	Court(Add);

	UStaticMesh* Sword = Asset<UStaticMesh>(TEXT("longsword"));
	for (int32 K = 0; K < 2; ++K)
	{
		USkeletalMesh* Mesh = Asset<USkeletalMesh>(FString(TEXT("SK_")) + Suits[K]);
		if (!Mesh || !Sword || !In->Suits[K].Load(FPaths::ProjectDir() / TEXT("Data/Made/models/fighters") / Suits[K] + TEXT(".txt"), *Mesh))
		{
			return false;
		}
		In->Fighters[K].Is = MakeUnique<Shown>(In->Suits[K].Costume);

		USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(this);
		Body->SetSkeletalMeshAsset(Mesh);
		Body->SetPhysicsAsset(In->Suits[K].Solid(Mesh, this));
		Body->SetAnimInstanceClass(UFFFighterPose::StaticClass());
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Body->bComponentUseFixedSkelBounds = false;
		Body->SetBoundsScale(1.6f);
		Add(Body);
		Bodies.Add(Body);

		UStaticMeshComponent* Blade = NewObject<UStaticMeshComponent>(this);
		Blade->SetStaticMesh(Sword);
		Blade->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Add(Blade);
		Swords.Add(Blade);
	}

	Glow = NewObject<UInstancedStaticMeshComponent>(this);
	Glow->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Glow->SetMaterial(0, Asset<UMaterialInterface>(TEXT("M_Spark")));
	Glow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Glow->SetCastShadow(false);
	Add(Glow);
	for (int32 I = 0; I < MostSparks; ++I)
	{
		Glow->AddInstance(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector));
	}
	Flash = NewObject<UPointLightComponent>(this);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetIntensityUnits(ELightUnits::Candelas);
	Flash->SetIntensity(0.f);
	Flash->SetLightColor(FLinearColor(1.f, 0.62f, 0.28f));
	Flash->SetAttenuationRadius(500.f);
	Flash->SetCastShadows(false);
	Add(Flash);

	Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	Camera->GetCameraComponent()->SetFieldOfView(42.f);
	return true;
}

/// The round court of Make/court.py around the middle of the fight, or a bare floor if the pack has no court.
void AFFFighters::Court(TFunctionRef<void(USceneComponent*)> Add)
{
	FVector At = FVector::ZeroVector;
	for (const auto& Step : In->Duel.Steps)
	{
		At += (FFFighterSpace::To(Stand(Step[0]).P) + FFFighterSpace::To(Stand(Step[1]).P)) / (2.0 * In->Duel.Steps.size());
	}
	At.Z = 0.0;
	UStaticMesh* Paved = Asset<UStaticMesh>(TEXT("court_floor"));
	UStaticMesh* Side = Asset<UStaticMesh>(TEXT("court_side"));

	// What the fallen lie on is always the same flat block; with a court it isn't seen.
	UStaticMeshComponent* Floor = NewObject<UStaticMeshComponent>(this);
	Floor->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Floor->SetRelativeScale3D(FVector(120.0, 120.0, 1.0));
	Floor->SetRelativeLocation(FVector(0.0, 0.0, -50.0));
	Floor->SetCollisionProfileName(TEXT("BlockAll"));
	if (UMaterialInterface* Ground = Asset<UMaterialInterface>(TEXT("M_Ground")))
	{
		Floor->SetMaterial(0, Ground);
	}
	Floor->SetVisibility(!Paved || !Side);
	Add(Floor);
	if (!Paved || !Side)
	{
		return;
	}
	const auto Put = [this, &Add](UStaticMesh* Mesh, const FVector& Where, double Yaw)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
		Part->SetStaticMesh(Mesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetRelativeLocationAndRotation(Where, FRotator(0.0, Yaw, 0.0));
		Add(Part);
	};
	Put(Paved, At, 0.0);
	// The numbers of Make/court.py: twelve sides, 10.5 m from the middle, and where the flame burns before each.
	constexpr int32 Sides = 12;
	constexpr double Radius = 1050.0, FlameIn = 62.0, FlameUp = 262.0;
	for (int32 K = 0; K < Sides; ++K)
	{
		const double Yaw = 360.0 * K / Sides;
		const FVector Out = FRotator(0.0, Yaw, 0.0).RotateVector(FVector(0.0, -1.0, 0.0));
		Put(Side, At + Out * Radius, Yaw);
		UPointLightComponent* Torch = NewObject<UPointLightComponent>(this);
		Torch->SetMobility(EComponentMobility::Movable);
		Torch->SetIntensityUnits(ELightUnits::Candelas);
		Torch->SetLightColor(FLinearColor(1.f, 0.50f, 0.20f));
		Torch->SetAttenuationRadius(1300.f);
		Torch->SetSourceRadius(8.f);
		// Every second one is enough to give shapes their shadows.
		Torch->SetCastShadows(K % 2 == 0);
		Torch->SetRelativeLocation(At + Out * (Radius - FlameIn) + FVector(0.0, 0.0, FlameUp));
		Add(Torch);
		Torches.Add(Torch);
	}
	Burn(0.f);
}

/// Flames are never still.
void AFFFighters::Burn(float Time)
{
	Burning += Time;
	for (int32 K = 0; K < Torches.Num(); ++K)
	{
		const float Beat = FMath::Sin(Burning * 9.f + K * 2.1f) * 0.10f + FMath::Sin(Burning * 23.f + K * 4.7f) * 0.07f;
		Torches[K]->SetIntensity(60.f * (1.f + Beat));
	}
}

/// Goes on by so many steps of the rules, and stops at every one of them on the way.
void AFFFighters::Advance(double Steps)
{
	const Replay& Duel = In->Duel;
	const double End = FMath::Min(Clock + Steps, double(Duel.Steps.size() - 1));
	while (Clock < End - 1e-6)
	{
		const int32 Step = FMath::FloorToInt32(Clock + 1e-6);
		const double Next = FMath::Min(double(Step + 1), End);
		const float Time = float((Next - Clock) / Replay::Rate);
		for (int32 K = 0; K < 2; ++K)
		{
			if (!In->Fighters[K].bFallen)
			{
				In->Fighters[K].Is->Go(Duel.Steps[Step][K], Duel.Steps[Step + 1][K], Next - Step, Duel.Strike, Time);
			}
		}
		Clock = Next;
		if (Next < Step + 1)
		{
			break;
		}
		for (; In->Event < Duel.Events.size() && Duel.Events[In->Event].Step <= Step + 2; ++In->Event)
		{
			const Happened& What = Duel.Events[In->Event];
			for (int32 K = 0; K < 2; ++K)
			{
				In->Fighters[K].Is->Feel(What, K);
			}
			if (What.What == Happened::Clash || What.What == Happened::Block || What.What == Happened::Parry)
			{
				const FVector At = FFFighterSpace::To(What.At);
				Flash->SetRelativeLocation(At);
				Flash->SetIntensity(What.What == Happened::Parry ? 90.f : 45.f);
				FRandomStream Chance(What.Step);
				for (int32 I = 0; I < (What.What == Happened::Parry ? 60 : 32); ++I)
				{
					Flying.Add({At, Chance.VRand() * Chance.FRandRange(80.f, 420.f) + FVector(0.0, 0.0, 90.0), float(Chance.FRandRange(0.15f, 0.5f))});
				}
			}
		}
	}
}

void AFFFighters::Draw(float Time)
{
	for (int32 K = 0; K < 2; ++K)
	{
		FInside::FFighter& One = In->Fighters[K];
		const FFFFighterSuit& Suit = In->Suits[K];
		USkeletalMeshComponent* Body = Bodies[K];
		if (One.bFallen)
		{
			// Unreal lets the body fall; the cloth still hangs on it as we work it out.
			One.Is->At = FFFighterSpace::From(Body->GetComponentTransform().GetRelativeTransform(GetActorTransform()));
			std::array<Place, FFFight::Bones> Lies = One.Is->Body.Now;
			for (int32 I = 0; I < Suit.Bone.Num(); ++I)
			{
				if (const int32 Bone = Suit.Costume.Own[I]; Bone >= 0)
				{
					Lies[Bone] = Suit.Joint(I, Body->GetBoneTransform(Suit.Bone[I], FTransform::Identity));
				}
			}
			One.Is->Wear.Step(Lies, One.Is->At, Time);
		}
		else
		{
			One.Before = One.Pose;
			One.StoodBefore = One.Stands;
			One.Stands = FFFighterSpace::To(One.Is->At);
			Body->SetRelativeTransform(One.Stands);
			Swords[K]->SetRelativeTransform(FFFighterSpace::To(One.Is->At * One.Is->Body.Sword));
		}
		Suit.Fill(One.Is->Wear.Now, One.Pose);
		if (UFFFighterPose* Pose = Cast<UFFFighterPose>(Body->GetAnimInstance()))
		{
			Pose->Bones = One.Pose;
		}
		const int32 Step = FMath::Min(FMath::FloorToInt32(Clock + 1e-6), int32(In->Duel.Steps.size()) - 1);
		if (!One.bFallen && !In->Duel.Steps[Step][K].N[Row::Alive])
		{
			Fall(K);
			for (int32 I = 0; One.Before.Num() == One.Pose.Num() && I < Suit.Bone.Num(); ++I)
			{
				// The fall goes on from how the body moved.
				const FName Name = Body->GetBoneName(Suit.Bone[I]);
				if (Suit.Costume.Own[I] >= 0 && Body->GetBodyInstance(Name))
				{
					const FVector From = One.StoodBefore.TransformPosition(One.Before[Suit.Bone[I]].GetLocation());
					const FVector To = One.Stands.TransformPosition(One.Pose[Suit.Bone[I]].GetLocation());
					Body->SetPhysicsLinearVelocity(GetActorRotation().RotateVector((To - From) / FMath::Max(Time, 0.001f)).GetClampedToMaxSize(450.0), false, Name);
				}
			}
		}
	}
}

void AFFFighters::Fall(int32 Who)
{
	In->Fighters[Who].bFallen = true;
	USkeletalMeshComponent* Body = Bodies[Who];
	Body->SetCollisionProfileName(TEXT("Ragdoll"));
	Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Body->SetAllBodiesSimulatePhysics(true);
	Body->SetSimulatePhysics(true);
	Body->WakeAllRigidBodies();
	UStaticMeshComponent* Sword = Swords[Who];
	Sword->SetCollisionProfileName(TEXT("PhysicsActor"));
	Sword->SetMassOverrideInKg(NAME_None, 1.6f);
	Sword->SetSimulatePhysics(true);
}

void AFFFighters::Sparks(float Time)
{
	Flash->SetIntensity(Flash->Intensity * FMath::Exp(-16.f * Time));
	for (int32 I = Flying.Num() - 1; I >= 0; --I)
	{
		FSpark& One = Flying[I];
		One.Left -= Time;
		One.Way = One.Way * FMath::Exp(-1.5f * Time) - FVector(0.0, 0.0, 981.0 * Time);
		One.At += One.Way * Time;
		if (One.Left <= 0.f || One.At.Z < 0.0)
		{
			Flying.RemoveAtSwap(I);
		}
	}
	for (int32 I = 0; I < MostSparks; ++I)
	{
		FTransform Is(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);
		if (Flying.IsValidIndex(I))
		{
			// A short bright line along its way; the cube is a metre wide.
			const FSpark& One = Flying[I];
			const double Thick = 0.004 * FMath::Min(1.f, One.Left * 6.f);
			Is = FTransform(FRotationMatrix::MakeFromX(One.Way).ToQuat(), One.At, FVector(One.Way.Size() * 0.00018 + 0.004, Thick, Thick));
		}
		Glow->UpdateInstanceTransform(I, Is, false, I == MostSparks - 1, true);
	}
}

/// From the side of the two, slowly round with them, so that every blade can be read.
void AFFFighters::Look(float Time)
{
	const FVector A = FFFighterSpace::To(In->Fighters[0].Is->At.P), B = FFFighterSpace::To(In->Fighters[1].Is->At.P);
	const FVector Aim = (A + B) * 0.5 + FVector(0.0, 0.0, 124.0);
	const FVector Line = B - A;
	const double Side = FMath::Atan2(Line.X, -Line.Y);
	const double Far = 390.0 + Line.Size2D() * 0.55;
	if (Time <= 0.f)
	{
		Middle = Aim;
		Round = Side;
		Away = Far;
	}
	else
	{
		// The line has two sides: stay on ours, and turn at most 35 degrees a second.
		const double Turn = FMath::FindDeltaAngleRadians(Round, Side);
		const double Near = FMath::Abs(Turn) > UE_DOUBLE_HALF_PI ? Turn - FMath::Sign(Turn) * UE_DOUBLE_PI : Turn;
		Round += FMath::Clamp(Near * (1.0 - FMath::Exp(-1.2 * Time)), -0.6 * Time, 0.6 * Time);
		Middle = FMath::Lerp(Middle, Aim, 1.0 - FMath::Exp(-3.0 * Time));
		Away = FMath::Lerp(Away, Far, 1.0 - FMath::Exp(-1.5 * Time));
	}
	const FVector Eye = Middle + FVector(FMath::Cos(Round), FMath::Sin(Round), 0.14) * Away;
	const FTransform Here = GetActorTransform();
	const FVector At = Here.TransformPosition(Eye), On = Here.TransformPosition(Middle);
	Camera->SetActorLocationAndRotation(At, (On - At).Rotation());
}

void AFFFighters::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (APlayerController* Eyes = GetWorld()->GetFirstPlayerController(); Eyes && Eyes->GetViewTarget() != Camera)
	{
		Eyes->SetViewTarget(Camera);
	}
	if (!bReady)
	{
		const double Waited = FPlatformTime::Seconds() - Asked;
		bReady = Waited > 5.0 && (FFReady::Missing(GetWorld()) == 0 || Waited > Patience);
		return;
	}
	Advance(DeltaTime * Replay::Rate);
	Draw(DeltaTime);
	Sparks(DeltaTime);
	Burn(DeltaTime);
	Look(DeltaTime);
	if (Clock >= double(In->Duel.Steps.size() - 1) - 1e-6)
	{
		SetActorTickEnabled(false);
		UKismetSystemLibrary::QuitGame(this, GetWorld()->GetFirstPlayerController(), EQuitPreference::Quit, false);
	}
}
