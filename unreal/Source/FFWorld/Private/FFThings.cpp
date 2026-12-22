#include "FFThings.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "FFThingsFile.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFWorld, Log, All);

namespace
{
	/// Copies are grouped by squares of this many cm, so that whole groups out of sight cost nothing.
	constexpr double Square = 102400.0;
	/// Further off, in cm, nobody sees the wind.
	constexpr int32 Windless = 9000;
}

AFFThings::AFFThings()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

void AFFThings::BeginPlay()
{
	Super::BeginPlay();
	const double Start = FPlatformTime::Seconds();
	const FString Path = FPaths::ProjectDir() / TEXT("Data/Made") / Places;
	TArray<uint8> Bytes;
	std::vector<FFThingsFile::Kind> Kinds;
	if (!FFileHelper::LoadFileToArray(Bytes, *Path) || !FFThingsFile::Read(Bytes.GetData(), Bytes.Num(), Kinds))
	{
		UE_LOG(LogFFWorld, Error, TEXT("%s can't be read."), *Path);
		return;
	}
	int32 Many = 0;
	for (const FFThingsFile::Kind& Kind : Kinds)
	{
		const FString Name = UTF8_TO_TCHAR(Kind.Name.c_str());
		const TObjectPtr<UStaticMesh>* Shape = Shapes.Find(FName(*Name));
		if (!Shape || !*Shape)
		{
			UE_LOG(LogFFWorld, Error, TEXT("No shape for %s."), *Name);
			continue;
		}
		TMap<FIntPoint, TArray<const FFThingsFile::Thing*>> Squares;
		for (const FFThingsFile::Thing& Thing : Kind.Things)
		{
			Squares.FindOrAdd(FIntPoint(FMath::FloorToInt32(Thing.X / Square), FMath::FloorToInt32(Thing.Y / Square))).Add(&Thing);
		}
		for (const auto& [Where, Things] : Squares)
		{
			// Shapes with lighter versions need the kind of copies that picks one for each group by distance.
			UHierarchicalInstancedStaticMeshComponent* Grouped =
				(*Shape)->GetNumLODs() > 1 && !(*Shape)->HasValidNaniteData() ? NewObject<UHierarchicalInstancedStaticMeshComponent>(this) : nullptr;
			UInstancedStaticMeshComponent* Copies = Grouped ? Grouped : NewObject<UInstancedStaticMeshComponent>(this);
			if (Grouped)
			{
				Grouped->bAutoRebuildTreeOnInstanceChanges = false;
			}
			Copies->SetMobility(EComponentMobility::Static);
			Copies->SetStaticMesh(*Shape);
			Copies->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Copies->SetCanEverAffectNavigation(false);
			Copies->SetCastShadow(!Shadowless.Contains(FName(*Name)));
			Copies->SetWorldPositionOffsetDisableDistance(Windless);
			Copies->SetNumCustomDataFloats(3);
			if (const float* Far = Reach.Find(FName(*Name)))
			{
				Copies->SetCullDistances(FMath::RoundToInt32(*Far * 0.7f), FMath::RoundToInt32(*Far));
			}
			Copies->SetupAttachment(RootComponent);
			TArray<FTransform> Stand;
			Stand.Reserve(Things.Num());
			for (const FFThingsFile::Thing* Thing : Things)
			{
				Stand.Emplace(FRotator(Thing->Pitch, Thing->Yaw, Thing->Roll), FVector(Thing->X, Thing->Y, Thing->Z), FVector(Thing->Size));
			}
			Copies->AddInstances(Stand, false, true);
			for (int32 i = 0; i < Things.Num(); ++i)
			{
				const uint8* Tint = Things[i]->Tint;
				const float Numbers[] = {Tint[0] / 255.f, Tint[1] / 255.f, Tint[2] / 255.f};
				Copies->SetCustomData(i, Numbers, false);
			}
			if (Grouped)
			{
				Grouped->BuildTreeIfOutdated(false, true);
			}
			// Registered last: everything reaches the graphics card in one go.
			Copies->RegisterComponent();
			AddInstanceComponent(Copies);
			Many += Things.Num();
		}
	}
	UE_LOG(LogFFWorld, Display, TEXT("%d things stand after %.0f ms."), Many, (FPlatformTime::Seconds() - Start) * 1000.0);
}
