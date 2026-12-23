#include "FFFactory.h"

#include "Algo/AnyOf.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FFFactoryModels.h"
#include "FFFactorySample.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/CommandLine.h"
#include "ff_draw.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFFactory, Log, All);

DECLARE_STATS_GROUP(TEXT("FFFactory"), STATGROUP_FFFactory, STATCAT_Advanced);
DECLARE_CYCLE_STAT(TEXT("Batches"), STAT_FFFactoryBatches, STATGROUP_FFFactory);
DECLARE_CYCLE_STAT(TEXT("Goods"), STAT_FFFactoryGoods, STATGROUP_FFFactory);
DECLARE_DWORD_COUNTER_STAT(TEXT("Goods shown"), STAT_FFFactoryGoodsShown, STATGROUP_FFFactory);
DECLARE_DWORD_COUNTER_STAT(TEXT("Batches changed"), STAT_FFFactoryChanged, STATGROUP_FFFactory);

static TAutoConsoleVariable<int32> ShadowReach(TEXT("ff.Factory.MovingShadows"), 40,
	TEXT("Up to how many metres the parts of machines move in their shadows too."), ECVF_Scalability);
static TAutoConsoleVariable<int32> GoodsShadowReach(TEXT("ff.Factory.GoodsShadows"), 20,
	TEXT("Up to how many metres goods on belts throw a shadow."), ECVF_Scalability);

namespace
{
/** As in crates/drawing. */
constexpr double SquareSide = 6400.0;
/** Parts of machines stand still beyond this, and fires and smoke are not drawn. */
constexpr int32 MovesWithin = 20000;
constexpr int32 EffectsWithin = 25000;
constexpr float LightsWithin = 6000.f;
/** The eye goes so far, in cm, before it is asked again which shadows move. */
constexpr double ShadowStep = 800.0;
constexpr int32 RoomStep = 256;
constexpr int32 MovedStep = 16;

/** Names in /Game/Made/Effects. */
const TPair<uint32, const TCHAR*> EffectNames[] = {{FF_DRAW_FIRE, TEXT("fire")}, {FF_DRAW_SMOKE, TEXT("smoke")},
	{FF_DRAW_STEAM, TEXT("steam")}, {FF_DRAW_SPARKS, TEXT("sparks")}, {FF_DRAW_DUST, TEXT("dust")}};

bool IsEffect(uint32 Kind)
{
	return Algo::AnyOf(EffectNames, [Kind](const TPair<uint32, const TCHAR*>& Each) { return Each.Key == Kind; });
}

/** Metres east, up, north to centimetres north, east, up. */
FVector Place(const float* At)
{
	const FFPlace::Cm P = FFPlace::FromMetres(At[0], At[1], At[2]);
	return FVector(P.X, P.Y, P.Z);
}

FQuat Facing(float Turn, float Rise)
{
	return FRotator(FMath::RadiansToDegrees(Rise), FMath::RadiansToDegrees(Turn), 0.0).Quaternion();
}

const FTransform NoCopy(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);
}

AFFFactory::AFFFactory()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AFFFactory::BeginPlay()
{
	Super::BeginPlay();
	Models = LoadObject<UFFFactoryModels>(nullptr, TEXT("/Game/Made/Factory/Models.Models"), nullptr, LOAD_NoWarn);
	if (!Models)
	{
		UE_LOG(LogFFFactory, Warning, TEXT("No machines and belts: run unreal/make.py models assets"));
		return;
	}
	for (const TPair<uint32, const TCHAR*>& Each : EffectNames)
	{
		const FString Path = FString::Printf(TEXT("/Game/Made/Effects/%s.%s"), Each.Value, Each.Value);
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn))
		{
			Effects.Add(Each.Key, Mesh);
		}
		else
		{
			UE_LOG(LogFFFactory, Warning, TEXT("No %s from machines: run unreal/make.py models assets"), Each.Value);
		}
	}
	Air = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Made/Effects/Air.Air"), nullptr, LOAD_NoWarn);
	if (FCString::Stristr(FCommandLine::Get(), TEXT("-FFFactorySample")))
	{
		SetActorTickEnabled(true);
		return;
	}
#ifdef FF_CLIENT_DRAWS
	if (UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>())
	{
		if (Link->Client() && Link->Library().draw_models(Link->Client(), TCHAR_TO_UTF8(*Models->Marks)) != FF_OK)
		{
			UE_LOG(LogFFFactory, Error, TEXT("The client core can't read the marks of the models."));
			return;
		}
		Listening = Link->OnFrame.AddUObject(this, &AFFFactory::OnFrame);
	}
#endif
}

void AFFFactory::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UFFLinkSubsystem* Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr)
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Reason);
}

void AFFFactory::OnFrame(const FfFrame&)
{
#ifdef FF_CLIENT_DRAWS
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	if (const FfDraw* Draw = Link->Library().draw(Link->Client()))
	{
		Show(*Draw, Eye());
	}
	while (const char* Name = Link->Library().draw_missing(Link->Client()))
	{
		UE_LOG(LogFFFactory, Warning, TEXT("%s was built and has no model."), UTF8_TO_TCHAR(Name));
	}
#endif
}

void AFFFactory::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	SampleTime += DeltaTime;
	const FFFactorySample Sample(Models->Marks, SampleTime, DeltaTime);
	Show(Sample.Draw, Eye());
}

FVector AFFFactory::Eye() const
{
	FVector At = FVector::ZeroVector;
	FRotator Way;
	if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Player->GetPlayerViewPoint(At, Way);
	}
	return At;
}

FString AFFFactory::ItemName(uint32 Item) const
{
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	if (!Link || !Link->Client() || IsActorTickEnabled())
	{
		return Item == 0 ? TEXT("iron_ore") : TEXT("iron_bar");
	}
	char Name[128] = {};
	Link->Library().name(Link->Client(), FF_ITEM, Item, Name, sizeof(Name));
	return UTF8_TO_TCHAR(Name);
}

void AFFFactory::Show(const FfDraw& Draw, const FVector& From)
{
	SetClock(Draw.clock);
	{
		SCOPE_CYCLE_COUNTER(STAT_FFFactoryBatches);
		INC_DWORD_STAT_BY(STAT_FFFactoryChanged, Draw.batch_count);
		for (size_t i = 0; i < Draw.batch_count; ++i)
		{
			ShowBatch(Draw.batches[i], Draw.rows + Draw.batches[i].first);
		}
	}
	StillShadows(From);
	ShowGoods(Draw, From);
	ShowMoved(Draw);
	ShowLights(From, Draw.clock);
}

void AFFFactory::SetClock(float Clock)
{
	if (Models->Clock)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Models->Clock, TEXT("Time"), Clock);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Models->Clock, TEXT("Before"), LastClock);
	}
	if (Air)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Air, TEXT("Time"), Clock);
	}
	LastClock = Clock;
}

void AFFFactory::StillShadows(const FVector& From)
{
	const FIntPoint Here(FMath::FloorToInt32(From.X / ShadowStep), FMath::FloorToInt32(From.Y / ShadowStep));
	const int32 Within = ShadowReach.GetValueOnGameThread();
	if (Here == ShadowsFor && Within == ShadowsWithin && !bNewBatches)
	{
		return;
	}
	ShadowsFor = Here;
	ShadowsWithin = Within;
	bNewBatches = false;
	for (TPair<uint64, FFFBatchView>& Each : Batches)
	{
		FFFBatchView& View = Each.Value;
		if (!View.Copies || !View.Copies->CastShadow)
		{
			continue;
		}
		const FVector2D Low(View.Square.X * SquareSide, View.Square.Y * SquareSide);
		const double Away = FMath::Sqrt(FBox2D(Low, Low + FVector2D(SquareSide, SquareSide)).ComputeSquaredDistanceToPoint(FVector2D(From)));
		// Belts, pipes and legs keep their outline while they run.
		const bool bMoves = View.bMachine && Away < Within * 100.0;
		if (bMoves != View.bShadowMoves)
		{
			View.bShadowMoves = bMoves;
			View.Copies->ShadowCacheInvalidationBehavior = bMoves ? EShadowCacheInvalidationBehavior::Auto : EShadowCacheInvalidationBehavior::Rigid;
			View.Copies->MarkRenderStateDirty();
		}
		// Every copy stands still there anyway; said for the whole square, it isn't drawn once more for its movement.
		const bool bStill = Away > MovesWithin;
		if (bStill != View.bStill)
		{
			View.bStill = bStill;
			View.Copies->SetEvaluateWorldPositionOffset(!bStill);
		}
	}
}

UStaticMesh* AFFFactory::MeshOf(const FfBatch& Batch) const
{
	if (IsEffect(Batch.kind))
	{
		return Effects.FindRef(Batch.kind);
	}
	return Models->Models.IsValidIndex(Batch.model) ? Models->Models[Batch.model].Get() : nullptr;
}

UInstancedStaticMeshComponent* AFFFactory::NewCopies(UStaticMesh* Mesh, const FVector& At, int32 Numbers)
{
	UInstancedStaticMeshComponent* Copies = NewObject<UInstancedStaticMeshComponent>(this);
	Copies->SetMobility(EComponentMobility::Movable);
	Copies->SetStaticMesh(Mesh);
	Copies->SetNumCustomDataFloats(Numbers);
	// The game asks the client core what is where. With collision, changing copies costs many times more.
	Copies->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Copies->SetGenerateOverlapEvents(false);
	Copies->SetCanEverAffectNavigation(false);
	// For bounced light Unreal would draw every copy near by once more from its sides, always in full detail: 20 to 25 ms
	// in a large factory. What is on the screen gives and takes bounced light all the same.
	Copies->bAffectDynamicIndirectLighting = false;
	Copies->bAffectDistanceFieldLighting = false;
	// Every copy has its own level of detail, so one square can hold near and far machines.
	Copies->bUseGpuLodSelection = true;
	Copies->SetupAttachment(RootComponent);
	Copies->SetRelativeLocation(At);
	Copies->RegisterComponent();
	return Copies;
}

void AFFFactory::ShowBatch(const FfBatch& Batch, const FfRow* Rows)
{
	const FVector Corner(Batch.north * SquareSide, Batch.east * SquareSide, 0.0);
	if (Batch.kind == FF_DRAW_LIGHT)
	{
		TArray<FVector>& Fires = Burning.FindOrAdd(FIntPoint(Batch.east, Batch.north));
		Fires.Reset();
		for (uint32 i = 0; i < Batch.count; ++i)
		{
			if (Rows[i].data[2] == FF_DRAW_RUNNING && Rows[i].length > 0.f)
			{
				Fires.Add(Place(Rows[i].at));
			}
		}
		return;
	}

	const uint64 Key = uint64(Batch.kind) << 60 | uint64(Batch.model & 0xffff) << 44
		| uint64(Batch.east & 0x3fffff) << 22 | uint64(Batch.north & 0x3fffff);
	if (Batch.count == 0)
	{
		FFFBatchView Gone;
		if (Batches.RemoveAndCopyValue(Key, Gone) && Gone.Copies)
		{
			Gone.Copies->DestroyComponent();
		}
		return;
	}
	FFFBatchView& View = Batches.FindOrAdd(Key);
	const bool bEffect = IsEffect(Batch.kind);
	const bool bNew = !View.Copies;
	if (bNew)
	{
		UStaticMesh* Mesh = MeshOf(Batch);
		if (!Mesh)
		{
			Batches.Remove(Key);
			return;
		}
		View.Copies = NewCopies(Mesh, Corner, 4);
		View.Copies->SetWorldPositionOffsetDisableDistance(bEffect ? 0 : MovesWithin);
		if (bEffect)
		{
			View.Copies->SetCastShadow(false);
			View.Copies->SetCullDistances(EffectsWithin * 9 / 10, EffectsWithin);
		}
		View.Square = FIntPoint(Batch.north, Batch.east);
		View.bMachine = Batch.kind == FF_DRAW_MACHINE;
		bNewBatches = true;
	}

	if (bNew || Batch.moved)
	{
		TArray<FTransform> Transforms;
		Transforms.Reserve(Batch.count);
		for (uint32 i = 0; i < Batch.count; ++i)
		{
			const FfRow& Row = Rows[i];
			// Fire and smoke rise straight up, whichever way the machine faces.
			const FQuat Turn = bEffect ? FQuat::Identity : Facing(Row.turn, Row.rise);
			const FVector Whole = bEffect ? FVector(Row.length)
				: Batch.kind == FF_DRAW_LEG ? FVector(1.0, 1.0, Row.length) : FVector(Row.length, 1.0, 1.0);
			const FVector Size = Row.length > 0.f ? Whole : FVector::ZeroVector;
			Transforms.Emplace(Turn, Place(Row.at) - Corner, Size);
		}
		if (View.Copies->GetInstanceCount() == static_cast<int32>(Batch.count))
		{
			View.Copies->BatchUpdateInstancesTransforms(0, Transforms, false, true, true);
		}
		else
		{
			View.Copies->ClearInstances();
			View.Copies->AddInstances(Transforms, false, false, false);
		}
	}
	for (uint32 i = 0; i < Batch.count; ++i)
	{
		View.Copies->SetCustomData(i, MakeArrayView(Rows[i].data, 4), i + 1 == Batch.count);
	}
}

void AFFFactory::ShowGoods(const FfDraw& Draw, const FVector& From)
{
	SCOPE_CYCLE_COUNTER(STAT_FFFactoryGoods);
	INC_DWORD_STAT_BY(STAT_FFFactoryGoodsShown, Draw.good_count);
	const double Within = FMath::Square(GoodsShadowReach.GetValueOnGameThread() * 100.0);
	TArray<const FfGood*> Sides[2];
	for (size_t p = 0; p < Draw.pile_count; ++p)
	{
		const FfPile& Pile = Draw.piles[p];
		Sides[0].Reset();
		Sides[1].Reset();
		for (uint32 i = 0; i < Pile.count; ++i)
		{
			const FfGood& Good = Draw.goods[Pile.first + i];
			Sides[FVector::DistSquared(Place(Good.at), From) < Within].Add(&Good);
		}
		ShowPile(Pile.item, false, Sides[0]);
		ShowPile(Pile.item, true, Sides[1]);
	}
}

void AFFFactory::ShowPile(uint32 Item, bool bShadow, TConstArrayView<const FfGood*> Goods)
{
	const int32 Count = Goods.Num();
	FFFPileView& View = Piles.FindOrAdd(uint64(Item) << 1 | uint64(bShadow));
	if (Count == 0 && View.Used == 0)
	{
		return;
	}
	if (!View.Copies)
	{
		const TObjectPtr<UStaticMesh>* Found = Models->Goods.Find(ItemName(Item));
		UStaticMesh* Mesh = Found ? Found->Get() : nullptr;
		if (!Mesh)
		{
			if (!Unknown.Contains(Item))
			{
				Unknown.Add(Item);
				UE_LOG(LogFFFactory, Warning, TEXT("%s lies on a belt and has no model."), *ItemName(Item));
			}
			return;
		}
		View.Copies = NewCopies(Mesh, FVector::ZeroVector, 1);
		View.Copies->SetCastShadow(bShadow);
	}
	if (Count > View.Now.Num())
	{
		const int32 Room = FMath::DivideAndRoundUp(Count * 3 / 2, RoomStep) * RoomStep;
		View.Now.Init(NoCopy, Room);
		View.Before.Init(NoCopy, Room);
		View.Hot.Init(0.f, Room);
		View.Copies->ClearInstances();
		View.Copies->AddInstances(View.Now, false, false, false);
		// Only after the copies are there, or it is forgotten again.
		View.Copies->SetHasPerInstancePrevTransforms(true);
	}
	for (int32 i = 0; i < Count; ++i)
	{
		const FfGood& Good = *Goods[i];
		const FQuat Turn = Facing(Good.turn, Good.rise);
		View.Now[i] = FTransform(Turn, Place(Good.at));
		View.Before[i] = FTransform(Turn, Place(Good.before));
		if (FMath::Abs(View.Hot[i] - Good.hot) > 0.02f)
		{
			View.Hot[i] = Good.hot;
			View.Copies->SetCustomDataValue(i, 0, Good.hot, false);
		}
	}
	for (int32 i = Count; i < View.Used; ++i)
	{
		View.Now[i] = View.Before[i] = NoCopy;
	}
	View.Used = Count;
	View.Copies->BatchUpdateInstancesTransforms(0, View.Now, View.Before, false, true, false);
}

void AFFFactory::ShowMoved(const FfDraw& Draw)
{
	// A library made before there were horses gives a shorter list of lists.
	if (Draw.size < sizeof(FfDraw))
	{
		return;
	}
	for (TPair<uint32, FFFMovedView>& Each : Moved)
	{
		Each.Value.Count = 0;
	}
	for (size_t i = 0; i < Draw.moved_count; ++i)
	{
		++Moved.FindOrAdd(Draw.moved[i].model).Count;
	}
	for (TPair<uint32, FFFMovedView>& Each : Moved)
	{
		FFFMovedView& View = Each.Value;
		if (!View.Copies)
		{
			UStaticMesh* Mesh = Models->Models.IsValidIndex(Each.Key) ? Models->Models[Each.Key].Get() : nullptr;
			if (!Mesh)
			{
				View.Count = 0;
				continue;
			}
			View.Copies = NewCopies(Mesh, FVector::ZeroVector, 4);
		}
		if (View.Count > View.Now.Num())
		{
			const int32 Room = FMath::DivideAndRoundUp(View.Count * 3 / 2, MovedStep) * MovedStep;
			View.Now.Init(NoCopy, Room);
			View.Before.Init(NoCopy, Room);
			View.Copies->ClearInstances();
			View.Copies->AddInstances(View.Now, false, false, false);
			View.Copies->SetHasPerInstancePrevTransforms(true);
		}
		// From here on it counts up again while the copies are filled in.
		View.Count = 0;
	}
	for (size_t i = 0; i < Draw.moved_count; ++i)
	{
		const FfMoved& Is = Draw.moved[i];
		FFFMovedView& View = Moved[Is.model];
		if (View.Copies)
		{
			View.Now[View.Count] = FTransform(Facing(Is.turn, Is.rise), Place(Is.at));
			View.Before[View.Count] = FTransform(Facing(Is.turn_before, Is.rise_before), Place(Is.before));
			View.Copies->SetCustomData(View.Count, MakeArrayView(Is.data, 4), false);
			++View.Count;
		}
	}
	for (TPair<uint32, FFFMovedView>& Each : Moved)
	{
		FFFMovedView& View = Each.Value;
		if (!View.Copies || (View.Count == 0 && View.Used == 0))
		{
			continue;
		}
		for (int32 i = View.Count; i < View.Used; ++i)
		{
			View.Now[i] = View.Before[i] = NoCopy;
		}
		View.Used = View.Count;
		View.Copies->BatchUpdateInstancesTransforms(0, View.Now, View.Before, false, true, false);
	}
}

void AFFFactory::ShowLights(const FVector& From, float Clock)
{
	TArray<TPair<float, FVector>> Near;
	for (const TPair<FIntPoint, TArray<FVector>>& Square : Burning)
	{
		const FVector2D Middle((Square.Key.Y + 0.5) * SquareSide, (Square.Key.X + 0.5) * SquareSide);
		if (FVector2D::Distance(Middle, FVector2D(From)) > LightsWithin + SquareSide)
		{
			continue;
		}
		for (const FVector& At : Square.Value)
		{
			const float Far = FVector::Dist(At, From);
			if (Far < LightsWithin)
			{
				Near.Emplace(Far, At);
			}
		}
	}
	Near.Sort([](const TPair<float, FVector>& A, const TPair<float, FVector>& B) { return A.Key < B.Key; });
	// Lights at the edge are dim, so that nobody sees them come and go.
	const float Edge = Near.IsValidIndex(MostLights) ? Near[MostLights].Key : LightsWithin;
	const int32 Count = FMath::Min(Near.Num(), MostLights);
	while (Lights.Num() < Count)
	{
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetCastShadows(false);
		Light->SetAttenuationRadius(700.f);
		Light->SetLightColor(FLinearColor(1.f, 0.42f, 0.13f));
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetupAttachment(RootComponent);
		Light->RegisterComponent();
		Lights.Add(Light);
	}
	for (int32 i = 0; i < Lights.Num(); ++i)
	{
		const bool bUsed = i < Count;
		Lights[i]->SetVisibility(bUsed);
		if (bUsed)
		{
			const float Flicker = 0.85f + 0.15f * FMath::Sin(Clock * 9.f + i * 2.4f) * FMath::Cos(Clock * 23.f + i);
			const float Strength = FMath::Clamp((Edge - Near[i].Key) / (Edge * 0.3f), 0.f, 1.f);
			Lights[i]->SetWorldLocation(Near[i].Value);
			Lights[i]->SetIntensity(40.f * Strength * Flicker);
		}
	}
}
