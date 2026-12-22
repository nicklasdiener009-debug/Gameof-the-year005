#include "FFYard.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "FFPlace.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFYard, Log, All);

namespace
{
	/// Of the main shaft, in radians a second. Everything else follows from the teeth.
	constexpr double Speed = 1.15;
	/// Of goods on belts, in centimetres a second.
	constexpr double BeltSpeed = 90.0;
	/// The hammer hangs this high before it falls, in radians.
	constexpr double Lifted = 0.3;

	FVector Place(const FFPlace::Cm& P) { return FVector(P.X, P.Y, P.Z); }
	FVector Place(const TArray<TSharedPtr<FJsonValue>>& V)
	{
		return Place(FFPlace::FromModel(V[0]->AsNumber(), V[1]->AsNumber(), V[2]->AsNumber()));
	}
	double Apart(const FString& Goods) { return Goods == TEXT("ore") ? 62.0 : Goods == TEXT("bars") ? 95.0 : Goods == TEXT("bloom") ? 105.0 : 80.0; }
}

AFFYard::AFFYard()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFFYard::BeginPlay()
{
	Super::BeginPlay();
	SetActorLocation(Place(FFPlace::Yard()));
	if (!Build())
	{
		UE_LOG(LogFFYard, Error, TEXT("No yard: run unreal/make.py models assets"));
		SetActorTickEnabled(false);
	}
}

bool AFFYard::Build()
{
	FString Text;
	TSharedPtr<FJsonObject> Plan;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("Data/Made/yard.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan)
	{
		return false;
	}
	const auto Add = [this](USceneComponent* Part)
	{
		Part->SetupAttachment(RootComponent);
		Part->RegisterComponent();
		AddInstanceComponent(Part);
	};

	TMap<FString, TArray<UInstancedStaticMeshComponent*>> Goods;
	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("parts")))
	{
		const TSharedPtr<FJsonObject> Part = Value->AsObject();
		const FString Name = Part->GetStringField(TEXT("name"));
		if (Name.StartsWith(TEXT("fx_")))
		{
			// Fire and smoke, placed below as often as needed.
			continue;
		}
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Made/Yard/%s.%s"), *Name, *Name));
		if (!Mesh)
		{
			UE_LOG(LogFFYard, Error, TEXT("Model %s is missing"), *Name);
			continue;
		}
		FString Kind;
		if (Part->TryGetStringField(TEXT("goods"), Kind))
		{
			UInstancedStaticMeshComponent* Many = NewObject<UInstancedStaticMeshComponent>(this);
			Many->SetStaticMesh(Mesh);
			Many->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			// Filled below, once for each belt that carries it.
			Goods.FindOrAdd(Kind).Add(Many);
			continue;
		}
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
		One->SetStaticMesh(Mesh);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetRelativeLocation(Place(Part->GetArrayField(TEXT("place"))));
		Add(One);
		FString Axis;
		if (Name == TEXT("hammer"))
		{
			Hammer = One;
		}
		else if (Part->TryGetStringField(TEXT("axis"), Axis))
		{
			const FFPlace::Spin Spin = FFPlace::FromModelAxis(char(Axis[0]));
			const double Turns = Part->GetNumberField(TEXT("turns"));
			Movers.Add({One, Place(Spin.Axis), Spin.Sign * Turns});
			if (Name == TEXT("camshaft"))
			{
				// Four cams lift the hammer in each turn.
				Beats = FMath::Abs(Turns) * 4.0 / UE_DOUBLE_TWO_PI;
			}
		}
	}

	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("belts")))
	{
		const TSharedPtr<FJsonObject> From = Value->AsObject();
		const FString Kind = From->GetStringField(TEXT("goods"));
		const TArray<UInstancedStaticMeshComponent*>* Models = Goods.Find(Kind);
		if (!Models)
		{
			continue;
		}
		FBelt Belt;
		double Long = 0.0;
		for (const TSharedPtr<FJsonValue>& Point : From->GetArrayField(TEXT("points")))
		{
			const FVector P = Place(Point->AsArray()) + FVector(0.0, 0.0, 2.0);
			Long += Belt.Points.IsEmpty() ? 0.0 : FVector::Distance(Belt.Points.Last(), P);
			Belt.Points.Add(P);
			Belt.Until.Add(Long);
		}
		Belt.Apart = Apart(Kind);
		Belt.Count = FMath::Max(1, int32(Long / Belt.Apart));
		Belt.bTumbled = Kind == TEXT("ore");
		for (const UInstancedStaticMeshComponent* Model : *Models)
		{
			UInstancedStaticMeshComponent* Many = NewObject<UInstancedStaticMeshComponent>(this);
			Many->SetStaticMesh(Model->GetStaticMesh());
			Many->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Add(Many);
			Belt.Goods.Add(Many);
		}
		for (int32 I = 0; I < Belt.Count; ++I)
		{
			Belt.Goods[I % Belt.Goods.Num()]->AddInstance(FTransform::Identity);
		}
		Belt.Before.SetNum(Belt.Goods.Num());
		for (UInstancedStaticMeshComponent* Many : Belt.Goods)
		{
			// Only after the copies are there, or it is forgotten again.
			Many->SetHasPerInstancePrevTransforms(true);
		}
		Belts.Add(MoveTemp(Belt));
	}

	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("lights")))
	{
		const TSharedPtr<FJsonObject> Lamp = Value->AsObject();
		const TArray<TSharedPtr<FJsonValue>>& C = Lamp->GetArrayField(TEXT("c"));
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		const double Strength = Lamp->GetNumberField(TEXT("e")) * 10.0;
		Light->SetRelativeLocation(Place(Lamp->GetArrayField(TEXT("p"))));
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(Strength);
		Light->SetLightColor(FLinearColor(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber()));
		Light->SetAttenuationRadius(Lamp->GetNumberField(TEXT("r")) * 100.0);
		Light->SetCastShadows(Lamp->GetNumberField(TEXT("e")) > 5.0);
		Add(Light);
		Fires.Add({Light, Strength, Light->GetRelativeLocation().Y * 0.03});
	}

	bool bSmokes = false;
	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("fx")))
	{
		const TSharedPtr<FJsonObject> Effect = Value->AsObject();
		const FString Kind = Effect->GetStringField(TEXT("k"));
		// The plan lists the puffs of the chimney one above the other; one column does it all.
		const bool bFirstSmoke = Kind == TEXT("smoke") && !bSmokes;
		if (Kind != TEXT("flame") && !bFirstSmoke)
		{
			continue;
		}
		bSmokes |= bFirstSmoke;
		const TCHAR* Name = bFirstSmoke ? TEXT("fx_smoke") : TEXT("fx_fire");
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
		One->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Made/Yard/%s.%s"), Name, Name)));
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		One->SetCastShadow(false);
		One->SetRelativeLocation(Place(Effect->GetArrayField(TEXT("p"))));
		// M_Fire and M_Smoke take their size from here.
		One->SetCustomPrimitiveDataFloat(0, bFirstSmoke ? 1.0f : float(Effect->GetNumberField(TEXT("s"))));
		Add(One);
	}
	return true;
}

void AFFYard::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Time += DeltaTime;
	for (const FMover& Mover : Movers)
	{
		Mover.Part->SetRelativeRotation(FQuat(Mover.Axis, FMath::Fmod(Time * Speed * Mover.Turns, UE_DOUBLE_TWO_PI)));
	}
	if (Hammer)
	{
		// Slowly up on a cam, then down in one blow.
		const double Beat = FMath::Frac(Time * Speed * Beats);
		const double High = Beat < 0.86 ? FMath::SmoothStep(0.0, 0.8, Beat) : 1.0 - FMath::Square((Beat - 0.86) / 0.14);
		const FFPlace::Spin Spin = FFPlace::FromModelAxis('z');
		Hammer->SetRelativeRotation(FQuat(Place(Spin.Axis), Spin.Sign * (0.12 + Lifted * High)));
	}
	for (const FFire& Fire : Fires)
	{
		const double T = Time * 9.0 + Fire.Phase;
		Fire.Light->SetIntensity(Fire.Strength * (1.0 + 0.10 * FMath::Sin(T) + 0.07 * FMath::Sin(T * 2.3 + 1.0) + 0.05 * FMath::Sin(T * 5.1)));
	}
	for (FBelt& Belt : Belts)
	{
		Carry(Belt);
	}
}

FVector AFFYard::Along(const FBelt& Belt, double At, FVector& Way)
{
	int32 I = 0;
	while (I < Belt.Points.Num() - 2 && At > Belt.Until[I + 1])
	{
		++I;
	}
	Way = (Belt.Points[I + 1] - Belt.Points[I]).GetSafeNormal();
	return Belt.Points[I] + Way * (At - Belt.Until[I]);
}

void AFFYard::Carry(FBelt& Belt) const
{
	const double Long = Belt.Until.Last();
	const double Gone = Time * BeltSpeed / Belt.Apart;
	const int32 Kinds = Belt.Goods.Num();
	for (int32 Kind = 0; Kind < Kinds; ++Kind)
	{
		TArray<FTransform> Places;
		// Each piece keeps its number while it travels, so it does not change shape.
		for (int32 I = Kind; I < Belt.Count; I += Kinds)
		{
			const double At = FMath::Fmod(I + Gone, double(Belt.Count)) * Long / Belt.Count;
			const int32 Trip = int32((I + Gone) / Belt.Count);
			FVector Way;
			const FVector Here = Along(Belt, At, Way);
			FQuat Turn = Way.ToOrientationQuat() * FQuat(FVector::UpVector, UE_DOUBLE_HALF_PI);
			if (Belt.bTumbled)
			{
				Turn *= FQuat(FVector::UpVector, (I * 7 + Trip * 3) * 1.3);
			}
			// Goods sink into the machine at both ends instead of popping.
			const double Size = FMath::Clamp(FMath::Min(At, Long - At) / 25.0, 0.02, 1.0);
			Places.Add(FTransform(Turn, Here, FVector(Size)));
		}
		if (!Places.IsEmpty())
		{
			// Without the places before, everything that moves leaves a smear.
			TArray<FTransform>& Before = Belt.Before[Kind];
			if (Before.Num() != Places.Num())
			{
				Before = Places;
			}
			for (int32 I = 0; I < Places.Num(); ++I)
			{
				// Back at the start of the belt, it did not fly there.
				if (FVector::DistSquared(Before[I].GetLocation(), Places[I].GetLocation()) > FMath::Square(100.0))
				{
					Before[I] = Places[I];
				}
			}
			Belt.Goods[Kind]->BatchUpdateInstancesTransforms(0, Places, Before, false, true, false);
			Before = MoveTemp(Places);
		}
	}
}
