#include "FFBlocks.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "FFBlocksFile.h"
#include "FFCopies.h"
#include "FFLandLooks.h"
#include "FFLinkSubsystem.h"
#include "FFPlace.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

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

	/// The .ffmodels file that was made for the land with these buildings, or nothing. Each land has its buildings
	/// in a .ffblocks file too, and the models lie beside that one or, as make.py assets needs them, in a folder
	/// of the same name.
	FString ModelsFor(const TArray<uint8>& Buildings)
	{
		TArray<FString> Lands;
		for (const TCHAR* Option : {TEXT("FFMap="), TEXT("FFRoundMap=")})
		{
			FString Map;
			if (FParse::Value(FCommandLine::Get(), Option, Map))
			{
				Lands.Add(FPaths::ChangeExtension(Map, TEXT("ffblocks")));
			}
		}
		const FString Folder = FPaths::ProjectDir() / TEXT("Data/Made");
		TArray<FString> Names;
		IFileManager::Get().FindFiles(Names, *(Folder / TEXT("*.ffblocks")), true, false);
		for (const FString& Name : Names)
		{
			Lands.Add(Folder / Name);
		}
		for (const FString& Land : Lands)
		{
			const FString Name = FPaths::GetBaseFilename(Land) + TEXT(".ffmodels");
			for (const FString& Models : {FPaths::GetPath(Land) / Name, Folder / FPaths::GetBaseFilename(Land) / Name})
			{
				TArray<uint8> Bytes;
				if (FPaths::FileExists(Models) && FFileHelper::LoadFileToArray(Bytes, *Land, FILEREAD_Silent) && Bytes == Buildings)
				{
					return Models;
				}
			}
		}
		return {};
	}

	/// The modelled buildings (world/abbey/gamemodels.py): each shape and where
	/// its copies stand. Gives the ground that they cover, in metres east and north; the plain boxes there are
	/// not drawn. Without the file, or if a shape was never imported, nothing is put up and nothing is covered.
	TArray<FBox2D> PutUpModels(AActor* Owner, const FString& Path)
	{
		FString Text;
		TSharedPtr<FJsonObject> File;
		if (!FPaths::FileExists(Path))
		{
			return {};
		}
		const TArray<TSharedPtr<FJsonValue>>*Names, *Rows, *Over;
		if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), File) ||
			!File || !File->TryGetArrayField(TEXT("meshes"), Names) || !File->TryGetArrayField(TEXT("copies"), Rows) ||
			!File->TryGetArrayField(TEXT("over"), Over))
		{
			UE_LOG(LogFFBlocks, Error, TEXT("%s can't be read."), *Path);
			return {};
		}
		TArray<UStaticMesh*> Shapes;
		for (const TSharedPtr<FJsonValue>& Name : *Names)
		{
			const FString One = Name->AsString();
			Shapes.Add(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Made/Abbey/Meshes/%s.%s"), *One, *One), nullptr, LOAD_NoWarn));
			if (!Shapes.Last())
			{
				UE_LOG(LogFFBlocks, Error, TEXT("No shape %s: run unreal/make.py assets with the abbey's models in Data/Made/abbey"), *One);
				return {};
			}
		}
		TArray<FFFCopies> Copies;
		Copies.SetNum(Shapes.Num());
		int32 Stand = 0;
		// Shape, x east, y up, z north in metres, turn from east towards north in degrees, size along its own axes.
		for (const TSharedPtr<FJsonValue>& Row : *Rows)
		{
			const TArray<TSharedPtr<FJsonValue>>& Of = Row->AsArray();
			const int32 Shape = Of.Num() == 8 ? int32(Of[0]->AsNumber()) : -1;
			if (!Copies.IsValidIndex(Shape))
			{
				continue;
			}
			const FFPlace::Cm At = FFPlace::FromMetres(Of[1]->AsNumber(), Of[2]->AsNumber(), Of[3]->AsNumber());
			// Unrotated, a model's east lies along its X and its south along its Y, so a quarter turn sets it on the map.
			Copies[Shape].Places.Emplace(FRotator(0, 90 - Of[4]->AsNumber(), 0), FVector(At.X, At.Y, At.Z),
				FVector(Of[5]->AsNumber(), Of[6]->AsNumber(), Of[7]->AsNumber()));
			++Stand;
		}
		for (int32 i = 0; i < Shapes.Num(); ++i)
		{
			if (Copies[i].Places.Num())
			{
				Copies[i].PutUp(Owner, Shapes[i]);
			}
		}
		// Each is a name, then west, south, east, north.
		TArray<FBox2D> Covered;
		for (const TSharedPtr<FJsonValue>& Row : *Over)
		{
			const TArray<TSharedPtr<FJsonValue>>& Of = Row->AsArray();
			if (Of.Num() == 5)
			{
				Covered.Emplace(FVector2D(Of[1]->AsNumber(), Of[2]->AsNumber()), FVector2D(Of[3]->AsNumber(), Of[4]->AsNumber()));
			}
		}
		UE_LOG(LogFFBlocks, Display, TEXT("%d models stand."), Stand);
		return Covered;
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
	Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr;
	if (Link)
	{
		Listening = Link->OnFrame.AddUObject(this, &AFFBlocks::OnFrame);
	}
}

void AFFBlocks::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Link)
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Reason);
}

void AFFBlocks::OnFrame(const FfFrame& Frame)
{
	if (!Stood || *Stood != Frame.land)
	{
		Stood = Frame.land;
		PutUp();
	}
}

void AFFBlocks::PutUp()
{
	TInlineComponentArray<UPrimitiveComponent*> Shapes(this);
	for (UPrimitiveComponent* Shape : Shapes)
	{
		Shape->DestroyComponent();
	}
	TInlineComponentArray<UPointLightComponent*> Lights(this);
	for (UPointLightComponent* Light : Lights)
	{
		Light->DestroyComponent();
	}
	const FFFLibrary& Library = Link->Library();
	TArray<uint8> Bytes;
	Bytes.SetNumUninitialized(int32(Library.buildings(Link->Client(), nullptr, 0)));
	if (Bytes.IsEmpty())
	{
		return;
	}
	Library.buildings(Link->Client(), Bytes.GetData(), size_t(Bytes.Num()));
	FFBlocksFile::All All;
	if (!FFBlocksFile::Read(Bytes.GetData(), size_t(Bytes.Num()), All))
	{
		UE_LOG(LogFFBlocks, Error, TEXT("What stands on this land can't be read."));
		return;
	}
	const UFFLandLooks* Made = LoadObject<UFFLandLooks>(nullptr, TEXT("/Game/Made/Brook/Looks.Looks"), nullptr, LOAD_NoWarn);
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!Made || !Cube)
	{
		UE_LOG(LogFFBlocks, Error, TEXT("No looks: run unreal/make.py models assets"));
		return;
	}
	const TArray<FBox2D> Modelled = PutUpModels(this, ModelsFor(Bytes));
	FFFCopies Copies[2];
	for (const FFBlocksFile::Block& One : All.Blocks)
	{
		// A box that a model covers is not drawn. It still stops a body; the simulation has it.
		const FVector2D West(One.Low.X / 1000.0, One.Low.Z / 1000.0), East(One.High.X / 1000.0, One.High.Z / 1000.0);
		if (Modelled.ContainsByPredicate([&](const FBox2D& Over) { return Over.IsInsideOrOn(West) && Over.IsInsideOrOn(East); }))
		{
			continue;
		}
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
	// The large maps have no modelled containers. Show where a chest stands
	// even after somebody has taken its contents.
	for (const FFBlocksFile::Spot& Spot : All.Spots)
	{
		if (Spot.Kind == "chest" && Modelled.IsEmpty())
		{
			const FFPlace::Cm At = ToCm(Spot.At);
			Copies[1].Places.Emplace(FRotator::ZeroRotator, FVector(At.X, At.Y, At.Z + 30), FVector(.65, 1, .6));
			Copies[1].Tints.Add(FVector3f(1.35f, .9f, .4f));
		}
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
	UE_LOG(LogFFBlocks, Display, TEXT("%d blocks and %d lamps stand."), Copies[0].Places.Num() + Copies[1].Places.Num(), Lamps);
}
