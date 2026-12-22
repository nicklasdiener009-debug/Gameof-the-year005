#include "FFPeople.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FFInside.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, FFPeople)
DEFINE_LOG_CATEGORY(LogFFPeople);

using namespace FFPerson;

namespace
{
	/// From here on the next simpler body, in centimetres.
	constexpr double SimplerFrom[] = {1200.0, 3500.0};
	/// Nobody is drawn beyond this.
	constexpr float SeenTo = 40000.f;
	/// Height of a saddle above the ground, in metres.
	constexpr float Saddle = 1.35f;

	/// Seconds between two poses, at this distance.
	float PoseEvery(double Away)
	{
		return Away < 2000.0 ? 0.f : Away < 5000.0 ? 1.f / 30.f : Away < 10000.0 ? 1.f / 15.f : 1.f / 8.f;
	}

	template <class T> T* Asset(const TCHAR* Name)
	{
		return LoadObject<T>(nullptr, *FString::Printf(TEXT("/Game/Made/People/%s.%s"), Name, Name), nullptr, LOAD_NoWarn);
	}
}

AFFPeople::AFFPeople()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

AFFPeople* AFFPeople::Of(const UWorld* World)
{
	const TActorIterator<AFFPeople> Found(World);
	return Found ? *Found : nullptr;
}

void AFFPeople::Hide(uint32 Player, bool bByOthers)
{
	if (bByOthers)
	{
		Hidden.Add(Player);
	}
	else
	{
		Hidden.Remove(Player);
	}
}

void AFFPeople::BeginPlay()
{
	Super::BeginPlay();
	if (!Load())
	{
		SetActorTickEnabled(false);
		return;
	}
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		Listening = Link->OnFrame.AddUObject(this, &AFFPeople::OnFrame);
	}
}

void AFFPeople::EndPlay(const EEndPlayReason::Type Why)
{
	if (UFFLinkSubsystem* Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr)
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Why);
}

/// Says in one line what is missing.
bool AFFPeople::Load()
{
	const TSharedPtr<FInside> New = MakeShared<FInside>();
	const auto Missing = [](const FString& What)
	{
		UE_LOG(LogFFPeople, Warning, TEXT("No people: %s. Run unreal/make.py models assets with the pack `people`"), *What);
		return false;
	};
	TArray<uint8> Bytes;
	std::string Why;
	if (!FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectDir() / TEXT("Data/Made/models/people/motion.bin")), FILEREAD_Silent))
	{
		return Missing(TEXT("motion.bin is missing"));
	}
	if (!New->Moves.Read(Bytes.GetData(), Bytes.Num(), Why))
	{
		return Missing(FString(TEXT("motion.bin: ")) + UTF8_TO_TCHAR(Why.c_str()));
	}
	for (const TCHAR* Name : {TEXT("SK_worker"), TEXT("SK_worker_1"), TEXT("SK_worker_2")})
	{
		USkeletalMesh* Mesh = Asset<USkeletalMesh>(Name);
		FFFPersonSuit Suit;
		if (!Mesh && !Meshes.IsEmpty())
		{
			break; // The nearer body goes on.
		}
		if (!Mesh || !Suit.Load(New->Moves, *Mesh))
		{
			Meshes.Reset();
			return Missing(FString(Name) + (Mesh ? TEXT(" has other bones than motion.bin") : TEXT(" is missing")));
		}
		Meshes.Add(Mesh);
		New->Suits.Add(MoveTemp(Suit));
	}
	Hammer = Asset<UStaticMesh>(TEXT("hammer"));
	if (USkeletalMesh* Mesh = Asset<USkeletalMesh>(TEXT("SK_arms")); Mesh && New->ArmsSuit.Load(New->Moves, *Mesh))
	{
		New->ArmsPose = MakeUnique<PersonPose>(New->Moves, 0);
		for (uint32 I = 0; I < uint32(Does::Many); ++I)
		{
			New->Below[I] = FMath::RadiansToDegrees(New->Moves.Below(Does(I)));
		}
		Arms = NewBody(Mesh);
		ArmsTool = NewTool();
		for (UPrimitiveComponent* Part : TArray<UPrimitiveComponent*>{Arms, ArmsTool})
		{
			// Drawn a little smaller and nearer to the eyes, so that no wall is in the way. Throws no shadow on the world.
			Part->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::FirstPerson;
			Part->SetCastShadow(false);
			Part->MarkRenderStateDirty();
		}
		Arms->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		ArmsTool->AttachToComponent(Arms, FAttachmentTransformRules::KeepRelativeTransform);
	}
	In = New;
	return true;
}

/// Hidden, until somebody needs it.
USkeletalMeshComponent* AFFPeople::NewBody(USkeletalMesh* Mesh)
{
	USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(this);
	Body->SetSkeletalMeshAsset(Mesh);
	Body->SetAnimInstanceClass(UFFPersonBody::StaticClass());
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	// Those of the model, with room for a run and a raised hammer: cheaper than looking at every bone.
	Body->bComponentUseFixedSkelBounds = true;
	Body->SetBoundsScale(1.5f);
	Body->SetVisibility(false);
	Body->SetupAttachment(RootComponent);
	Body->RegisterComponent();
	AddInstanceComponent(Body);
	// First we say how the bones are, then Unreal takes them.
	Body->AddTickPrerequisiteActor(this);
	return Body;
}

UStaticMeshComponent* AFFPeople::NewTool()
{
	UStaticMeshComponent* Tool = NewObject<UStaticMeshComponent>(this);
	Tool->SetMobility(EComponentMobility::Movable);
	Tool->SetStaticMesh(Hammer);
	Tool->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Tool->SetVisibility(false);
	Tool->SetupAttachment(RootComponent);
	Tool->RegisterComponent();
	AddInstanceComponent(Tool);
	return Tool;
}

int32 AFFPeople::TakeBody()
{
	TSet<int32> Used;
	for (const TPair<uint32, FPerson>& One : In->People)
	{
		Used.Add(One.Value.Body);
	}
	for (int32 I = 0; I < Bodies.Num(); ++I)
	{
		if (!Used.Contains(I))
		{
			return I;
		}
	}
	USkeletalMeshComponent* Body = NewBody(Meshes[0]);
	Body->SetCullDistance(SeenTo);
	Bodies.Add(Body);
	UStaticMeshComponent* Tool = NewTool();
	Tool->SetCullDistance(5000.f);
	Tool->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform);
	Tools.Add(Tool);
	return Bodies.Num() - 1;
}

void AFFPeople::Leave(FPerson& One)
{
	if (One.Body != INDEX_NONE)
	{
		Bodies[One.Body]->SetVisibility(false);
		Tools[One.Body]->SetVisibility(false);
	}
	One.Body = One.Level = INDEX_NONE;
}

/// Notes are only there for one frame, so they are heard here and not while drawing.
void AFFPeople::OnFrame(const FfFrame& Frame)
{
	In->Doings.Hear(Frame);
}

void AFFPeople::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const FfFrame* Frame = Link ? Link->Frame() : nullptr;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Player && !bOrdered)
	{
		// The controller lets the game's time pass and moves the eyes. We come after it.
		AddTickPrerequisiteActor(Player);
		bOrdered = true;
	}
	if (!Frame || Frame->state != FF_PLAYING)
	{
		for (TPair<uint32, FPerson>& One : In->People)
		{
			Leave(One.Value);
		}
		In->People.Reset();
		if (Arms)
		{
			Arms->SetVisibility(false);
			ArmsTool->SetVisibility(false);
		}
		return;
	}
	Draw(*Link, *Frame, DeltaTime);
	if (Arms)
	{
		DrawArms(*Frame, DeltaTime);
	}
}

void AFFPeople::Draw(const UFFLinkSubsystem& Link, const FfFrame& Frame, float Time)
{
	if (!In->bMountsKnown)
	{
		if (const FfCatalogue* All = Link.Library().catalogue(Link.Client()))
		{
			for (size_t I = 0; I < All->buildable_count; ++I)
			{
				if (All->buildables[I].list == FF_TRANSPORT && All->buildables[I].sort == FF_MOUNT)
				{
					In->Mounts.Add(All->buildables[I].id);
				}
			}
			In->bMountsKnown = true;
		}
	}
	TMap<uint32, const FfVehicle*> Rides;
	for (size_t I = 0; I < Frame.vehicle_count; ++I)
	{
		if (Frame.vehicles[I].rider >= 0)
		{
			Rides.Add(uint32(Frame.vehicles[I].rider), &Frame.vehicles[I]);
		}
	}
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const FVector From = Player && Player->PlayerCameraManager ? Player->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;

	for (TPair<uint32, FPerson>& One : In->People)
	{
		One.Value.bStillThere = false;
	}
	for (size_t I = 0; I < Frame.body_count; ++I)
	{
		const FfBody& Is = Frame.bodies[I];
		FPerson& One = In->People.FindOrAdd(Is.player);
		One.bStillThere = true;
		const FfVehicle* const* Ride = Rides.Find(Is.player);
		const FfPoint& Feet = Ride ? (*Ride)->feet : Is.feet;
		const FVector At = FFPlace::Vector(Feet);
		const double Away = FVector::Dist(At, From);
		if (Hidden.Contains(Is.player) || Away > SeenTo)
		{
			Leave(One);
			continue;
		}
		if (One.Body == INDEX_NONE)
		{
			One.Pose = MakeUnique<PersonPose>(In->Moves, Is.player);
			One.Here = One.Waited = 0.f;
			One.Body = TakeBody();
			Bodies[One.Body]->SetVisibility(true);
		}
		USkeletalMeshComponent* Body = Bodies[One.Body];
		UStaticMeshComponent* Tool = Tools[One.Body];
		const double Yaw = FFPlace::Yaw(Ride ? (*Ride)->heading : Is.turn);
		Body->SetWorldLocationAndRotation(At, FFPersonSpace::Facing(Yaw));

		int32 Level = 0;
		for (const double Step : SimplerFrom)
		{
			// A little later on the way out than on the way in, or it would flicker at the border.
			Level += Away > Step * (One.Level > Level ? 0.92 : 1.0);
		}
		Level = FMath::Min(Level, Meshes.Num() - 1);
		const bool bOther = Level != One.Level;
		if (bOther && Body->GetSkeletalMeshAsset() != Meshes[Level])
		{
			Body->SetSkeletalMeshAsset(Meshes[Level]);
		}
		One.Level = Level;

		One.Here += Time;
		One.Waited += Time;
		// Whom nobody sees needs no pose. Unreal says it a moment late, so those who just came get one.
		const bool bSeen = One.Here < 0.5f || Body->WasRecentlyRendered(0.2f);
		if (bSeen && (bOther || One.Waited >= PoseEvery(Away)))
		{
			const Work Now = In->Doings.Of(Is, Frame);
			Seen What;
			// Unreal's X, Z and Y are x, y and z of the poses.
			What.X = At.X / 100.0;
			What.Y = At.Z / 100.0;
			What.Z = At.Y / 100.0;
			What.Yaw = Wrap(float(FMath::DegreesToRadians(90.0 - Yaw)));
			What.Seconds = One.Waited;
			What.bOnGround = !(Is.moving & FF_IN_AIR);
			What.LookUp = Now.LookUp;
			What.What = Now.What;
			What.For = Now.For;
			What.bCarries = Now.bCarries || (Ride && !In->Mounts.Contains((*Ride)->id)); // hands on the cart
			What.Seat = Ride && In->Mounts.Contains((*Ride)->id) ? Saddle : 0.f;
			const auto Land = [&Link](double North, double East)
			{
				return float(Link.Library().height(Link.Client(), FMath::RoundToInt32(East * 1000.0), FMath::RoundToInt32(North * 1000.0)) / 1000.0);
			};
			// On a floor or stairs the land says nothing about where the feet stand.
			const bool bOnLand = Away < SimplerFrom[1] && FMath::Abs(Land(What.X, What.Z) - What.Y) < 0.06;
			One.Pose->Step(What, bOnLand ? PersonPose::Ground(Land) : PersonPose::Ground());
			One.Waited = 0.f;
			if (UFFPersonBody* Shown = Cast<UFFPersonBody>(Body->GetAnimInstance()))
			{
				In->Suits[Level].Fill(One.Pose->Now, Shown->Bones);
			}
			Tool->SetRelativeTransform(FFPersonSpace::To(One.Pose->Tool()));
			Tool->SetVisibility(Hammer && One.Pose->HasHammer());
		}
	}
	for (auto One = In->People.CreateIterator(); One; ++One)
	{
		if (!One.Value().bStillThere)
		{
			Leave(One.Value());
			One.RemoveCurrent();
		}
	}
}
