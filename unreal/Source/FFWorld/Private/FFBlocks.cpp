#include "FFBlocks.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "FFBlocksFile.h"
#include "FFCopies.h"
#include "FFLandLooks.h"
#include "FFPlace.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFBlocks, Log, All);

namespace
{
	/// What each kind is made of, and its colour on top of that.
	struct FLook
	{
		const TCHAR* Kind;
		bool Timber;
		FVector3f Tint;
	};
	const FLook BoxLooks[] = {
		{TEXT("wall"), false, FVector3f(1.f, .96f, .88f)}, {TEXT("stone"), false, FVector3f(.80f, .82f, .84f)},
		{TEXT("pillar"), false, FVector3f(1.1f, 1.06f, .98f)}, {TEXT("stairs"), false, FVector3f(.95f, .92f, .86f)},
		{TEXT("fence"), false, FVector3f(.72f, .74f, .72f)}, {TEXT("floor"), true, FVector3f(.80f, .72f, .62f)},
		{TEXT("roof"), true, FVector3f(.42f, .40f, .40f)}, {TEXT("cover"), true, FVector3f(1.f, .90f, .76f)},
		{TEXT("timber"), true, FVector3f(.86f, .72f, .58f)}};

	FFPlace::Cm ToCm(const FFBlocksFile::Place& At)
	{
		return FFPlace::FromMetres(At.X / 1000.0, At.Y / 1000.0, At.Z / 1000.0);
	}
}

AFFBlocks::AFFBlocks()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void AFFBlocks::BeginPlay()
{
	Super::BeginPlay();
	FString Map;
	if (!FParse::Value(FCommandLine::Get(), TEXT("FFMap="), Map))
	{
		return;
	}
	const FString Path = FPaths::ChangeExtension(Map, TEXT("ffblocks"));
	TArray<uint8> Bytes;
	if (!FPaths::FileExists(Path))
	{
		return;
	}
	FFBlocksFile::All All;
	if (!FFileHelper::LoadFileToArray(Bytes, *Path) || !FFBlocksFile::Read(Bytes.GetData(), size_t(Bytes.Num()), All))
	{
		UE_LOG(LogFFBlocks, Error, TEXT("%s can't be read."), *Path);
		return;
	}
	const UFFLandLooks* Made = LoadObject<UFFLandLooks>(nullptr, TEXT("/Game/Made/Brook/Looks.Looks"), nullptr, LOAD_NoWarn);
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!Made || !Cube)
	{
		UE_LOG(LogFFBlocks, Error, TEXT("No looks: run unreal/make.py models assets"));
		return;
	}
	FFFCopies Copies[2];
	for (const FFBlocksFile::Block& One : All.Blocks)
	{
		const FString Kind = UTF8_TO_TCHAR(All.Kinds[One.Kind].c_str());
		const FLook* Look = BoxLooks;
		for (const FLook& Each : BoxLooks)
		{
			Look = Kind == Each.Kind ? &Each : Look;
		}
		const FFPlace::Cm Low = ToCm(One.Low), High = ToCm(One.High);
		const FVector From(Low.X, Low.Y, Low.Z), To(High.X, High.Y, High.Z);
		FFFCopies& Mine = Copies[Look->Timber];
		// The engine's cube is a metre wide, around its middle.
		Mine.Places.Emplace(FRotator::ZeroRotator, (From + To) / 2, (To - From).GetAbs() / 100);
		Mine.Tints.Add(Look->Tint);
	}
	for (int32 Timber = 0; Timber < 2; ++Timber)
	{
		if (Copies[Timber].Places.Num())
		{
			Copies[Timber].PutUp(this, Cube)->SetMaterial(0, Timber ? Made->Timber : Made->Stone);
		}
	}
	int32 Lamps = 0;
	for (const FFBlocksFile::Spot& Spot : All.Spots)
	{
		if (Spot.Kind != "lamp")
		{
			continue;
		}
		const FFPlace::Cm At = ToCm(Spot.At);
		UPointLightComponent* Lamp = NewObject<UPointLightComponent>(this);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetupAttachment(RootComponent);
		Lamp->SetRelativeLocation(FVector(At.X, At.Y, At.Z));
		Lamp->SetLightColor(FLinearColor(1.f, .62f, .30f));
		Lamp->SetIntensityUnits(ELightUnits::Lumens);
		Lamp->SetIntensity(1800.f);
		Lamp->SetAttenuationRadius(1600.f);
		// There are dozens of them, and shadows of lamps are among the dearest things.
		Lamp->SetCastShadows(false);
		Lamp->RegisterComponent();
		AddInstanceComponent(Lamp);
		++Lamps;
	}
	UE_LOG(LogFFBlocks, Display, TEXT("%d blocks and %d lamps stand."), int32(All.Blocks.size()), Lamps);
}
