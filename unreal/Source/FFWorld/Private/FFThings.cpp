#include "FFThings.h"

#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "FFCopies.h"
#include "FFThingsFile.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFWorld, Log, All);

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
			Squares.FindOrAdd(FIntPoint(FMath::FloorToInt32(Thing.X / FFFCopies::Square), FMath::FloorToInt32(Thing.Y / FFFCopies::Square))).Add(&Thing);
		}
		for (const auto& [Where, Things] : Squares)
		{
			FFFCopies Copies;
			Copies.Shadow = !Shadowless.Contains(FName(*Name));
			if (const float* Far = Reach.Find(FName(*Name)))
			{
				Copies.Reach = *Far;
			}
			Copies.Places.Reserve(Things.Num());
			Copies.Tints.Reserve(Things.Num());
			for (const FFThingsFile::Thing* Thing : Things)
			{
				Copies.Places.Emplace(FRotator(Thing->Pitch, Thing->Yaw, Thing->Roll), FVector(Thing->X, Thing->Y, Thing->Z), FVector(Thing->Size));
				Copies.Tints.Emplace(Thing->Tint[0] / 255.f, Thing->Tint[1] / 255.f, Thing->Tint[2] / 255.f);
			}
			Copies.PutUp(this, *Shape);
			Many += Things.Num();
		}
	}
	UE_LOG(LogFFWorld, Display, TEXT("%d things stand after %.0f ms."), Many, (FPlatformTime::Seconds() - Start) * 1000.0);
}
