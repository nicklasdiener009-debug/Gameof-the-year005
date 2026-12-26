#include "FFBlows.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FFLibrary.h"
#include "FFLinkSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

namespace
{
	const FLinearColor Steel(3.0f, 1.5f, 0.45f);
	const FLinearColor Gold(5.0f, 3.2f, 0.9f);
	const FLinearColor Drops(0.30f, 0.012f, 0.008f);
	const FLinearColor Dust(0.42f, 0.36f, 0.27f);
	/// Gale, frost, ember.
	const FLinearColor Spells[] = {{0.75f, 0.95f, 1.0f}, {0.35f, 0.9f, 2.6f}, {4.0f, 1.1f, 0.2f}};

	constexpr int32 Most = 400;
	/// Farther away nobody sees a line this thin, in cm.
	constexpr double SeenTo = 6000.0;
	/// Seconds that the streak behind a blade lasts, and its pieces.
	constexpr float Streak = 0.11f;
	constexpr int32 MostPast = 24;

	/// From the guard to the tip, in cm, as content/source/fights.json has the weapons: longsword, axe, mace, dagger, fists, bow, shield.
	constexpr double Lengths[] = {95.0, 80.0, 70.0, 42.0, 15.0, 0.0, 75.0};

	/// The same for one that is made with a long shaft or a short grip.
	double Length(const FfSword& Is) { return Lengths[Is.weapon] * (Is.made[1] == 2 ? 1.12 : Is.made[1] == 3 ? 0.88 : 1.0); }

	bool Swings(const FfSword& Is) { return Is.weapon < UE_ARRAY_COUNT(Lengths) && Lengths[Is.weapon] > 0.0; }

	/// The guard of the weapon and its way, as the fight rules have the arms: see ff-combat, and FFDoings.h of FFPeople.
	void Hold(const FfSword& Is, FVector& Guard, FVector& Way)
	{
		const FQuat Body = FRotator(0.0, Is.turn, 0.0).Quaternion();
		const FVector Arm = FRotator(0.45 * Is.pitch - 32.0, 0.62 * Is.yaw, 0.0).Vector() * (47.0 + Is.reach * 100.0);
		Guard = FFPlace::Vector(Is.feet) + Body.RotateVector(FVector(0.0, 0.0, 140.0 + Is.lift * 100.0) + Arm);
		Way = Body.RotateVector(FRotator(Is.pitch, Is.yaw, 0.0).Vector());
	}

	const FfSword* SwordOf(const FfFights& Fights, uint32 Player)
	{
		for (const FfSword& Sword : MakeArrayView(Fights.swords, Fights.sword_count))
		{
			if (Sword.player == Player)
			{
				return &Sword;
			}
		}
		return nullptr;
	}

	/// What the struck part wears: 0 work clothes to 3 plate.
	uint32 Worn(const FfSword* Who, int32 Part)
	{
		return !Who || Part < 0 ? 0 : Who->armour[Part == 0 ? 0 : Part < 3 ? 1 : 2];
	}
}

AFFBlows::AFFBlows()
{
	PrimaryActorTick.bCanEverTick = true;
	Lines = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Lines"));
	RootComponent = Lines;
	Lines->SetMobility(EComponentMobility::Movable);
	Lines->SetNumCustomDataFloats(4);
	Lines->SetCastShadow(false);
	Lines->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Lines->SetVisibility(false);
	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Lines);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetIntensityUnits(ELightUnits::Candelas);
	Flash->SetIntensity(0.f);
	Flash->SetAttenuationRadius(500.f);
	Flash->SetCastShadows(false);
	Flash->SetVisibility(false);
	Chance.Initialize(1);
}

void AFFBlows::BeginPlay()
{
	Super::BeginPlay();
	// The same lines as the building tool's; it says when they are missing.
	UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Made/Player/M_Line.M_Line"), nullptr, LOAD_NoWarn);
	UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	if (!Material || !Link)
	{
		SetActorTickEnabled(false);
		return;
	}
	Lines->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Lines->SetMaterial(0, Material);
	Listening = Link->OnFrame.AddUObject(this, &AFFBlows::OnFrame);
}

void AFFBlows::EndPlay(const EEndPlayReason::Type Why)
{
	if (UFFLinkSubsystem* Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr)
	{
		Link->OnFrame.Remove(Listening);
	}
	Super::EndPlay(Why);
}

/// Blows are only there for one frame, so they are heard here and not while drawing.
void AFFBlows::OnFrame(const FfFrame& Frame)
{
	if (Frame.state != FF_PLAYING)
	{
		return;
	}
	for (const FfBlow& Blow : MakeArrayView(Frame.fights->blows, Frame.fights->blow_count))
	{
		Meet(Frame, Blow);
	}
}

void AFFBlows::Meet(const FfFrame& Frame, const FfBlow& Blow)
{
	const FfFights& Fights = *Frame.fights;
	const FVector At = FFPlace::Vector(Blow.at);
	if (FVector::Dist(At, FFPlace::Vector(Frame.me.feet)) > SeenTo)
	{
		return;
	}
	const FfSword* By = SwordOf(Fights, Blow.by);
	const FfSword* Who = SwordOf(Fights, Blow.who);
	// Sparks and dust fly when a strike lands on this screen. What the word on it adds later is blood and the gold of a parry.
	const uint32 What = Blow.what != FF_TOUCHED ? Blow.what : Blow.part >= 0 ? FF_STRUCK : FF_BLOCKED_BLOW;
	// From whoever strikes to where it met.
	FVector Way = By ? At - FFPlace::Vector(By->feet) : FVector::UpVector;
	Way.Z = 0.0;
	Way = Way.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	switch (What)
	{
	case FF_STRUCK:
	{
		const uint32 Armour = Worn(Who, Blow.part);
		// Mail and plate throw sparks. How hard strangers strike each other is not told.
		if (!Blow.felt && Armour >= 2)
		{
			Burst(At, -Way, Steel, 14, 260.f, 0.9f);
			Light(At, Steel, 12.f);
		}
		else if (!Blow.felt)
		{
			Burst(At, Way, Dust, 12, 130.f, 1.0f);
		}
		// At home a blow takes nothing, and nobody bleeds.
		if (Blow.damage > 0.f && Blow.who != uint32(Frame.me.player))
		{
			Burst(At, Way, Drops, 6 + FMath::Min(FMath::RoundToInt32(Blow.damage * 0.6f), 18), 240.f, 0.6f);
		}
		break;
	}
	case FF_BLOCKED_BLOW:
	case FF_CLASHED:
	{
		if (Blow.felt)
		{
			break;
		}
		const bool bSoft = By && By->weapon == 4;
		Burst(At, -Way, bSoft ? Dust : Steel, bSoft ? 8 : 26, bSoft ? 110.f : 330.f, 1.0f);
		if (!bSoft)
		{
			Light(At, Steel, 40.f);
		}
		break;
	}
	case FF_PARRIED:
		Burst(At, -Way, Gold, 48, 460.f, 1.0f);
		Light(At, Gold, 90.f);
		break;
	case FF_SPELL_BURST:
	{
		const FLinearColor& Colour = Spells[FMath::Clamp(Blow.part, 0, 2)];
		for (int32 I = 0; I < 60 && Bits.Num() < Most; ++I)
		{
			const double Angle = UE_DOUBLE_TWO_PI * I / 60.0;
			FBit& Bit = Bits.Emplace_GetRef();
			Bit.At = At + FVector(0.0, 0.0, Chance.FRandRange(5.f, 60.f));
			Bit.Way = FVector(FMath::Cos(Angle), FMath::Sin(Angle), Chance.FRandRange(0.f, 0.9f)) * Chance.FRandRange(300.f, 750.f);
			Bit.Colour = Colour;
			Bit.Left = Bit.Whole = Chance.FRandRange(0.25f, 0.6f);
			Bit.Thick = 1.4f;
			Bit.Slows = 4.f;
			Bit.Falls = Blow.part == 2 ? -120.f : 300.f;
		}
		Light(At + FVector(0.0, 0.0, 60.0), Colour, 120.f);
		break;
	}
	default:
		break;
	}
}

/// `Wide`: 0 all one way to 1 all round.
void AFFBlows::Burst(const FVector& At, const FVector& Way, const FLinearColor& Colour, int32 Count, float Speed, float Wide)
{
	const bool bGlows = Colour.R > 1.f;
	for (int32 I = 0; I < Count && Bits.Num() < Most; ++I)
	{
		FBit& Bit = Bits.Emplace_GetRef();
		Bit.At = At + Chance.VRand() * 3.0;
		Bit.Way = (Way * 0.6 + Chance.VRand() * Wide) * Speed * Chance.FRandRange(0.3f, 1.2f) + FVector(0.0, 0.0, 70.0);
		Bit.Colour = Colour;
		Bit.Left = Bit.Whole = Chance.FRandRange(0.15f, 0.5f);
		Bit.Thick = bGlows ? 0.45f : 1.1f;
		Bit.Slows = bGlows ? 1.5f : 5.f;
		Bit.Falls = bGlows ? 981.f : 420.f;
	}
}

void AFFBlows::Light(const FVector& At, const FLinearColor& Colour, float Candelas)
{
	Flash->SetWorldLocation(At);
	Flash->SetLightColor(Colour.GetClamped(0.f, 1.f));
	Flash->SetIntensity(FMath::Max(Flash->Intensity, Candelas));
	Flash->SetVisibility(true);
}

void AFFBlows::Line(const FVector& From, const FVector& To, float Thick, const FLinearColor& Colour)
{
	const FVector Along = To - From;
	const double Length = Along.Size();
	if (Length < 0.05 || Places.Num() >= Most)
	{
		return;
	}
	// The engine's cube is 1 m wide.
	Places.Emplace(FRotationMatrix::MakeFromX(Along).ToQuat(), (From + To) / 2.0, FVector(Length, Thick, Thick) / 100.0);
	Colours.Append({Colour.R, Colour.G, Colour.B, Colour.A});
}

/// Streaks behind blades that strike, and a glint on others' blades in the moment in which they can't turn back.
void AFFBlows::Follow(const FfFights& Fights, float Time)
{
	for (TPair<uint32, FBlade>& One : Blades)
	{
		One.Value.bStillThere = false;
		for (FPast& Past : One.Value.Past)
		{
			Past.Age += Time;
		}
		One.Value.Past.RemoveAll([](const FPast& Past) { return Past.Age > Streak; });
	}
	for (const FfSword& Is : MakeArrayView(Fights.swords, Fights.sword_count))
	{
		FBlade& Blade = Blades.FindOrAdd(Is.player);
		Blade.bStillThere = true;
		const uint32 Before = Blade.Doing;
		Blade.Doing = Is.doing;
		if (!Swings(Is))
		{
			continue;
		}
		FVector Guard, Way;
		Hold(Is, Guard, Way);
		const FVector Tip = Guard + Way * Length(Is);
		if (Is.doing == FF_STRIKES && Before == FF_WINDS_UP && !Is.own && Bits.Num() + 6 < Most)
		{
			for (const FVector& Out : {FVector::UpVector, FVector::RightVector, FVector::ForwardVector})
			{
				for (const double Side : {-1.0, 1.0})
				{
					FBit& Bit = Bits.Emplace_GetRef();
					Bit.At = Tip + Out * Side * 5.0;
					Bit.Way = Out * Side * 90.0;
					Bit.Colour = FLinearColor(2.6f, 2.4f, 2.0f);
					Bit.Left = Bit.Whole = 0.16f;
					Bit.Thick = 0.9f;
					Bit.Long = 0.12f;
					Bit.Falls = 0.f;
				}
			}
		}
		if (Is.doing == FF_STRIKES)
		{
			if (Blade.Past.Num() >= MostPast)
			{
				Blade.Past.RemoveAt(0);
			}
			Blade.Past.Add({Tip, Guard + Way * Length(Is) * 0.62});
		}
		// Slow parts of a strike leave nothing behind: only what really cuts through the air.
		for (int32 I = 1; I < Blade.Past.Num(); ++I)
		{
			const FPast& A = Blade.Past[I - 1];
			const FPast& B = Blade.Past[I];
			const double Speed = FVector::Dist(A.Tip, B.Tip) / FMath::Max(A.Age - B.Age, 0.001f);
			const float Much = float(FMath::Clamp((Speed - 350.0) / 900.0, 0.0, 1.0)) * (1.f - B.Age / Streak);
			if (Much > 0.02f)
			{
				Line(A.Tip, B.Tip, 1.6f * Much + 0.3f, FLinearColor(0.95f, 0.95f, 0.9f, 0.42f * Much));
				Line(A.Middle, B.Middle, 1.0f * Much + 0.3f, FLinearColor(0.8f, 0.8f, 0.78f, 0.18f * Much));
			}
		}
	}
	for (auto One = Blades.CreateIterator(); One; ++One)
	{
		if (!One.Value().bStillThere)
		{
			One.RemoveCurrent();
		}
	}
}

void AFFBlows::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController(); Player && !bOrdered)
	{
		// The controller lets the game's time pass. We come after it.
		AddTickPrerequisiteActor(Player);
		bOrdered = true;
	}
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const FfFrame* Frame = Link ? Link->Frame() : nullptr;
	Places.Reset();
	Colours.Reset();
	if (Frame && Frame->state == FF_PLAYING)
	{
		Follow(*Frame->fights, DeltaTime);
	}
	else
	{
		Blades.Reset();
		Bits.Reset();
	}
	for (int32 I = Bits.Num() - 1; I >= 0; --I)
	{
		FBit& Bit = Bits[I];
		Bit.Left -= DeltaTime;
		if (Bit.Left <= 0.f)
		{
			Bits.RemoveAtSwap(I);
			continue;
		}
		Bit.Way = Bit.Way * FMath::Exp(-Bit.Slows * DeltaTime) - FVector(0.0, 0.0, Bit.Falls * DeltaTime);
		Bit.At += Bit.Way * DeltaTime;
		FLinearColor Colour = Bit.Colour;
		Colour.A = FMath::Min(1.f, 2.f * Bit.Left / Bit.Whole);
		Line(Bit.At - Bit.Way.GetSafeNormal() * (Bit.Way.Size() * Bit.Long + 0.4), Bit.At, Bit.Thick, Colour);
	}
	if (Flash->IsVisible())
	{
		Flash->SetIntensity(Flash->Intensity * FMath::Exp(-16.f * DeltaTime));
		Flash->SetVisibility(Flash->Intensity > 0.5f);
	}
	if (Places.IsEmpty())
	{
		if (Lines->IsVisible())
		{
			Lines->SetVisibility(false);
			Lines->ClearInstances();
		}
		return;
	}
	Lines->SetVisibility(true);
	const int32 Has = Lines->GetInstanceCount();
	if (Has < Places.Num())
	{
		// Never fewer again in the same fight: what isn't used has no size.
		TArray<FTransform> New;
		New.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), FMath::Min(Most, Places.Num() + 32) - Has);
		Lines->AddInstances(New, false, true);
	}
	const int32 Count = Lines->GetInstanceCount();
	for (int32 I = 0; I < Count; ++I)
	{
		const bool bUsed = I < Places.Num();
		Lines->UpdateInstanceTransform(I, bUsed ? Places[I] : FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), true, I == Count - 1, true);
		if (bUsed)
		{
			Lines->SetCustomData(I, MakeArrayView(&Colours[I * 4], 4), I == Count - 1);
		}
	}
}
