#include "FFThings.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "FFCopies.h"
#include "FFThingsFile.h"
#include "Materials/MaterialInterface.h"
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
	PutUp(false);
	Listening = FFFSpare::Listen(FConsoleCommandDelegate::CreateWeakLambda(this, [this, Was = FFFSpare::Now()]() mutable
	{
		if (const FFFSpare Now = FFFSpare::Now(); Now != Was)
		{
			Was = Now;
			PutUp(true);
		}
	}));
}

void AFFThings::EndPlay(const EEndPlayReason::Type Reason)
{
	IConsoleManager::Get().UnregisterConsoleVariableSink_Handle(Listening);
	Super::EndPlay(Reason);
}

void AFFThings::PutUp(bool OnlySmall)
{
	const FFFSpare Spare = FFFSpare::Now();
	for (const TWeakObjectPtr<UInstancedStaticMeshComponent>& Old : Small)
	{
		if (Old.IsValid())
		{
			Old->DestroyComponent();
		}
	}
	Small.Reset();
	FFFCopies::SwitchShades(this, Spare.SimpleShades);
	if (Water && PlainWater)
	{
		Water->GetStaticMeshComponent()->SetMaterial(0, Spare.PlainWater ? PlainWater.Get() : nullptr);
	}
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
		const float* Far = Reach.Find(FName(*Name));
		if (OnlySmall && !Far)
		{
			continue;
		}
		TMap<FIntPoint, TArray<const FFThingsFile::Thing*>> Squares;
		uint32 Number = 0;
		for (const FFThingsFile::Thing& Thing : Kind.Things)
		{
			if (Far && !Spare.Keeps(Number++))
			{
				continue;
			}
			Squares.FindOrAdd(FIntPoint(FMath::FloorToInt32(Thing.X / FFFCopies::Square), FMath::FloorToInt32(Thing.Y / FFFCopies::Square))).Add(&Thing);
		}
		for (const auto& [Where, Things] : Squares)
		{
			FFFCopies Copies;
			Copies.Shadow = !Shadowless.Contains(FName(*Name));
			if (Far)
			{
				Copies.Reach = *Far * Spare.Reach;
				Copies.Shadow &= Spare.Shadows;
			}
			Copies.Sway = 3000.f * Spare.Wind;
			const double Larger = Far ? Spare.Size() : 1.0;
			Copies.Places.Reserve(Things.Num());
			Copies.Tints.Reserve(Things.Num());
			for (const FFThingsFile::Thing* Thing : Things)
			{
				Copies.Places.Emplace(FRotator(Thing->Pitch, Thing->Yaw, Thing->Roll), FVector(Thing->X, Thing->Y, Thing->Z), FVector(Thing->Size * Larger));
				Copies.Tints.Emplace(Thing->Tint[0] / 255.f, Thing->Tint[1] / 255.f, Thing->Tint[2] / 255.f);
			}
			Copies.Shade = Shades.FindRef(*Shape).Get();
			UInstancedStaticMeshComponent* Up = Copies.PutUp(this, *Shape);
			if (Far)
			{
				Small.Add(Up);
			}
			Many += Things.Num();
		}
	}
	UE_LOG(LogFFWorld, Display, TEXT("%d things stand after %.0f ms."), Many, (FPlatformTime::Seconds() - Start) * 1000.0);
}
