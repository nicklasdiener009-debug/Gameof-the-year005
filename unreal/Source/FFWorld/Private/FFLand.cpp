#include "FFLand.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FFCopies.h"
#include "FFLandLooks.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFLand, Log, All);

namespace
{
	/// So many seconds in each picture go into the land at most, except for what lies under the feet.
	constexpr double Budget = 0.003;
	/// Tiles whose trees are collected in each picture.
	constexpr int32 PlantedAtOnce = 60;
	/// How many tiles' tables are kept.
	constexpr int32 Kept = 400;
	/// Shadows of the ground itself matter only near by.
	constexpr int32 ShadowStep = 2;
}

AFFLand::AFFLand()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void AFFLand::BeginPlay()
{
	Super::BeginPlay();
	Looks = LoadObject<UFFLandLooks>(nullptr, TEXT("/Game/Made/Brook/Looks.Looks"), nullptr, LOAD_NoWarn);
	Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr;
	if (!Looks || !Looks->Ground || !Link || !Link->Client())
	{
		UE_LOG(LogFFLand, Warning, TEXT("No land: %s"), Looks ? TEXT("no game is running") : TEXT("run unreal/make.py models assets"));
		SetActorTickEnabled(false);
	}
}

#ifdef FF_TILE

static_assert(FFTileShape::Points == FF_HEIGHTS && FFTileShape::Waters == FF_WATERS && FFTileShape::Cell * (FFTileShape::Points - 1) == FF_TILE * 100.f);

bool AFFLand::Find()
{
	if (Tiles)
	{
		return true;
	}
	const FfLand* Land = Link->Library().land(Link->Client());
	if (!Land || !Land->tiles)
	{
		return false;
	}
	Tiles = int32(Land->tiles);
	Corner = Land->corner * 100.0;
	for (size_t i = 0; i < Land->thing_kind_count; ++i)
	{
		const FName Sort(UTF8_TO_TCHAR(Land->thing_kinds[i].id));
		Sorts.Add(Sort);
		if (!Looks->Things.Contains(Sort))
		{
			UE_LOG(LogFFLand, Error, TEXT("No shape for %s."), *Sort.ToString());
		}
	}
	return true;
}

void AFFLand::Tick(float Seconds)
{
	Super::Tick(Seconds);
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player || !Find())
	{
		return;
	}
	FVector Eyes;
	FRotator Way;
	Player->GetPlayerViewPoint(Eyes, Way);
	// Unreal's X is north: rows.
	const double Wide = FF_TILE * 100.0;
	const FIntPoint Middle(FMath::FloorToInt32((Eyes.Y - Corner) / Wide), FMath::FloorToInt32((Eyes.X - Corner) / Wide));
	if (Middle != Around)
	{
		Plan(Middle);
	}
	const double Start = FPlatformTime::Seconds();
	while (Todo.Num())
	{
		const auto [At, Step] = Todo.Last();
		const bool UnderFoot = FMath::Max(FMath::Abs(At.X - Around.X), FMath::Abs(At.Y - Around.Y)) <= 1;
		if (!UnderFoot && FPlatformTime::Seconds() - Start > Budget)
		{
			return;
		}
		Todo.Pop(EAllowShrinking::No);
		Draw(At, Step);
	}
	if (!Planted && FPlatformTime::Seconds() - Start < Budget)
	{
		Planted = !Plant();
	}
}

void AFFLand::Plan(FIntPoint Middle)
{
	Around = Middle;
	const auto Away = [Middle](FIntPoint At) { return FMath::Max(FMath::Abs(At.X - Middle.X), FMath::Abs(At.Y - Middle.Y)); };
	TArray<FIntPoint> Gone;
	for (const auto& [At, Tile] : Drawn)
	{
		// One tile more than is drawn anew, so that walking to and fro over a border costs nothing.
		if (!FFTileShape::StepAt(FMath::Max(Away(At) - 1, 0)))
		{
			Gone.Add(At);
		}
	}
	for (const FIntPoint At : Gone)
	{
		Forget(At);
	}
	Todo.Reset();
	int32 Far = 0;
	while (FFTileShape::StepAt(Far + 1))
	{
		++Far;
	}
	for (int32 Row = FMath::Max(Middle.Y - Far, 0); Row <= FMath::Min(Middle.Y + Far, Tiles - 1); ++Row)
	{
		for (int32 Column = FMath::Max(Middle.X - Far, 0); Column <= FMath::Min(Middle.X + Far, Tiles - 1); ++Column)
		{
			const FIntPoint At(Column, Row);
			const int32 Step = FFTileShape::StepAt(Away(At));
			const FTile* Tile = Drawn.Find(At);
			// What is finer than it has to be may stay until it is one tile further off.
			if (!Tile || Tile->Step > Step || Tile->Step < FFTileShape::StepAt(FMath::Max(Away(At) - 1, 0)))
			{
				Todo.Emplace(At, Step);
			}
		}
	}
	Todo.Sort([&Away](const TPair<FIntPoint, int32>& A, const TPair<FIntPoint, int32>& B) { return Away(A.Key) > Away(B.Key); });
}

const AFFLand::FRaw* AFFLand::Read(FIntPoint At)
{
	if (const FRaw* Found = Known.Find(At))
	{
		return Found;
	}
	if (At.X < 0 || At.Y < 0 || At.X >= Tiles || At.Y >= Tiles)
	{
		return nullptr;
	}
	const FfTile* Tile = Link->Library().tile(Link->Client(), uint32(At.X), uint32(At.Y));
	if (!Tile)
	{
		return nullptr;
	}
	if (Known.Num() >= Kept)
	{
		Known.Reset();
	}
	FRaw& Raw = Known.Add(At);
	Raw.Heights.Append(Tile->heights, FF_HEIGHTS * FF_HEIGHTS);
	Raw.Kinds.Append(Tile->ground, FF_HEIGHTS * FF_HEIGHTS);
	Raw.Water.Append(Tile->water, FF_WATERS * FF_WATERS);
	return &Raw;
}

void AFFLand::Draw(FIntPoint At, int32 Step)
{
	constexpr int32 N = FF_HEIGHTS, W = FFTileShape::Wide;
	// Reading a tile may throw out all others that are kept, so each one is used at once.
	TArray<float> Heights;
	Heights.SetNumZeroed(W * W);
	TArray<uint8> Kinds;
	TArray<float> Levels;
	{
		const FRaw* Own = Read(At);
		if (!Own)
		{
			return;
		}
		for (int32 Row = 0; Row < N; ++Row)
		{
			FMemory::Memcpy(&Heights[(Row + 1) * W + 1], &Own->Heights[Row * N], N * sizeof(float));
		}
		Kinds = Own->Kinds;
		Levels = Own->Water;
	}
	const FRaw* South = Read(At + FIntPoint(0, -1));
	for (int32 i = 0; i < N; ++i)
	{
		Heights[i + 1] = South ? South->Heights[(N - 2) * N + i] : Heights[W + i + 1];
	}
	const FRaw* North = Read(At + FIntPoint(0, 1));
	for (int32 i = 0; i < N; ++i)
	{
		Heights[(W - 1) * W + i + 1] = North ? North->Heights[N + i] : Heights[(W - 2) * W + i + 1];
	}
	const FRaw* West = Read(At + FIntPoint(-1, 0));
	for (int32 i = 0; i < N; ++i)
	{
		Heights[(i + 1) * W] = West ? West->Heights[i * N + N - 2] : Heights[(i + 1) * W + 1];
	}
	const FRaw* East = Read(At + FIntPoint(1, 0));
	for (int32 i = 0; i < N; ++i)
	{
		Heights[(i + 1) * W + W - 1] = East ? East->Heights[i * N + 1] : Heights[(i + 1) * W + W - 2];
	}

	UStaticMeshComponent* Ground = Build(FFTileShape::Ground(Heights.GetData(), Kinds.GetData(), Step), At, Looks->Ground, TEXT("Ground"));
	Ground->SetCastShadow(Step <= ShadowStep);
	FTile& Tile = Drawn.FindOrAdd(At);
	if (UStaticMeshComponent* Old = Tile.Ground.Get())
	{
		Old->DestroyComponent();
	}
	Tile.Ground = Ground;
	if (!Tile.Step && Looks->Water)
	{
		const FFTileShape::Shape Water = FFTileShape::Water(Levels.GetData(), FF_DRY + 1.f);
		if (!Water.Triangles.empty())
		{
			UStaticMeshComponent* Pool = Build(Water, At, Looks->Water, TEXT("Water"));
			Pool->SetCastShadow(false);
			Tile.Water = Pool;
		}
	}
	Tile.Step = Step;
}

bool AFFLand::Plant()
{
	if (NextTile < Tiles * Tiles)
	{
		for (int32 i = 0; i < PlantedAtOnce && NextTile < Tiles * Tiles; ++i, ++NextTile)
		{
			const FfTile* Tile = Link->Library().tile(Link->Client(), uint32(NextTile % Tiles), uint32(NextTile / Tiles));
			for (size_t k = 0; Tile && k < Tile->thing_count; ++k)
			{
				const FfThing& Thing = Tile->things[k];
				const FFFLandLook* Look = Sorts.IsValidIndex(Thing.kind) ? Looks->Things.Find(Sorts[Thing.kind]) : nullptr;
				if (!Look || Look->Shapes.IsEmpty())
				{
					continue;
				}
				const double Size = Look->Size * Thing.scale;
				const FFPlace::Cm Foot = FFPlace::FromMetres(Thing.x, Thing.y, Thing.z);
				const FVector Place(Foot.X, Foot.Y, Foot.Z - Look->Sunk * Size);
				const FIntPoint Square(FMath::FloorToInt32(Place.X / FFFCopies::Square), FMath::FloorToInt32(Place.Y / FFFCopies::Square));
				// The same shape every time, whatever is drawn first.
				const int32 Which = int32((NextTile + k) % Look->Shapes.Num());
				Groups.FindOrAdd(MakeTuple(int32(Thing.kind), Which, Square)).Places.Emplace(FRotator(0.0, Thing.turn * 360.0, 0.0), Place, FVector(Size));
			}
		}
		return true;
	}
	if (auto One = Groups.CreateIterator(); One)
	{
		const auto [Sort, Which, Square] = One.Key();
		UStaticMesh* Shape = Looks->Things[Sorts[Sort]].Shapes[Which];
		if (Shape)
		{
			FFFCopies Copies;
			Copies.Places = MoveTemp(One.Value().Places);
			Copies.PutUp(this, Shape);
		}
		One.RemoveCurrent();
		return true;
	}
	return false;
}

#else

// The library in use has no land yet.
bool AFFLand::Find() { return false; }
void AFFLand::Tick(float Seconds) { Super::Tick(Seconds); }
void AFFLand::Plan(FIntPoint) {}
void AFFLand::Draw(FIntPoint, int32) {}
const AFFLand::FRaw* AFFLand::Read(FIntPoint) { return nullptr; }
bool AFFLand::Plant() { return false; }

#endif

void AFFLand::Forget(FIntPoint At)
{
	FTile Tile;
	if (Drawn.RemoveAndCopyValue(At, Tile))
	{
		for (UStaticMeshComponent* One : {Tile.Ground.Get(), Tile.Water.Get()})
		{
			if (One)
			{
				One->DestroyComponent();
			}
		}
	}
}

UStaticMeshComponent* AFFLand::Build(const FFTileShape::Shape& Shape, FIntPoint At, UMaterialInterface* Material, const TCHAR* Slot)
{
	FMeshDescription Mesh;
	FStaticMeshAttributes Table(Mesh);
	Table.Register();
	const int32 Corners = int32(Shape.Corners.size()), Triangles = int32(Shape.Triangles.size() / 3);
	Mesh.ReserveNewVertices(Corners);
	Mesh.ReserveNewVertexInstances(Corners);
	Mesh.ReserveNewTriangles(Triangles);
	auto Places = Table.GetVertexPositions();
	auto Normals = Table.GetVertexInstanceNormals();
	auto Tangents = Table.GetVertexInstanceTangents();
	auto Signs = Table.GetVertexInstanceBinormalSigns();
	auto Colours = Table.GetVertexInstanceColors();
	auto Pictures = Table.GetVertexInstanceUVs();
	for (const FFTileShape::Corner& One : Shape.Corners)
	{
		const FVertexID Point = Mesh.CreateVertex();
		Places[Point] = FVector3f(One.X, One.Y, One.Z);
		const FVertexInstanceID Use = Mesh.CreateVertexInstance(Point);
		const FVector3f Up(One.Nx, One.Ny, One.Nz);
		Normals[Use] = Up;
		Tangents[Use] = (FVector3f(1.f, 0.f, 0.f) - Up * Up.X).GetSafeNormal();
		Signs[Use] = 1.f;
		// Unreal stores the colours of corners bent as for a screen; this bends them back, so that the numbers arrive as they are.
		Colours[Use] = FVector4f(FLinearColor::FromSRGBColor(FColor(
			uint8(One.Lies[0] * 255.f + .5f), uint8(One.Lies[1] * 255.f + .5f), uint8(One.Lies[2] * 255.f + .5f), uint8(One.Lies[3] * 255.f + .5f))));
		Pictures.Set(Use, 0, FVector2f(One.Y / 100.f, -One.X / 100.f));
	}
	const FPolygonGroupID Group = Mesh.CreatePolygonGroup();
	Table.GetPolygonGroupMaterialSlotNames()[Group] = Slot;
	for (int32 i = 0; i < Triangles; ++i)
	{
		const FVertexInstanceID Uses[] = {
			FVertexInstanceID(int32(Shape.Triangles[3 * i])), FVertexInstanceID(int32(Shape.Triangles[3 * i + 1])), FVertexInstanceID(int32(Shape.Triangles[3 * i + 2]))};
		Mesh.CreateTriangle(Group, Uses);
	}

	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	UStaticMesh* Model = NewObject<UStaticMesh>(Part, NAME_None, RF_Transient);
	FStaticMaterial Look(Material, Slot);
#if WITH_EDITORONLY_DATA
	Look.ImportedMaterialSlotName = Slot;
#endif
	Model->GetStaticMaterials().Add(Look);
	UStaticMesh::FBuildMeshDescriptionsParams How;
	How.bMarkPackageDirty = false;
	How.bBuildSimpleCollision = false;
	How.bCommitMeshDescription = false;
	How.bFastBuild = true;
	Model->BuildFromMeshDescriptions({&Mesh}, How);

	Part->SetMobility(EComponentMobility::Movable);
	Part->SetStaticMesh(Model);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetCanEverAffectNavigation(false);
	Part->SetupAttachment(RootComponent);
	const double Wide = FFTileShape::Cell * (FFTileShape::Points - 1);
	Part->SetRelativeLocation(FVector(Corner + At.Y * Wide, Corner + At.X * Wide, 0.0));
	Part->RegisterComponent();
	return Part;
}
