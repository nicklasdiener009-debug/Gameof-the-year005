#include "FFHands.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "FFKeys.h"
#include "FFLinkSubsystem.h"
#include "Materials/MaterialInterface.h"
#include "Misc/ConfigCacheIni.h"

namespace
{
	const FLinearColor Good(0.25f, 0.75f, 1.6f, 0.75f);
	const FLinearColor Bad(1.8f, 0.22f, 0.12f, 0.75f);
	const FLinearColor Going(1.9f, 0.6f, 0.1f, 0.75f);
	const FLinearColor Coming(0.18f, 0.45f, 0.9f, 0.35f);
	const FLinearColor Into(0.15f, 0.55f, 2.0f, 0.95f);
	const FLinearColor Out(2.0f, 0.85f, 0.12f, 0.95f);
	const FLinearColor Caught(2.0f, 1.7f, 0.5f, 0.95f);

	/// cm.
	constexpr double Thin = 1.2;
	constexpr double Thick = 2.4;
	/// Seconds in which the sketch does most of its way to a new place.
	constexpr double Glide = 0.045;
	/// Farther than this it jumps.
	constexpr double GlideMost = 400.0;
	constexpr double SaidFor = 1.2;

	/// A number key that stays down this long puts what was in hand on that number.
	constexpr double PinAfter = 0.4;
	const TCHAR* const KeptBar = TEXT("FactoryFighter.Bar");
	/// The outline of what was placed: how long it shows, and how much it swells.
	constexpr double FlashFor = 0.25;
	constexpr double FlashSwell = 0.05;
	/// A refused click: how long the sketch shakes, how often it swings and how far in cm.
	constexpr double ShakeFor = 0.2;
	constexpr double ShakeSwings = 3.0;
	constexpr double ShakeFar = 7.0;

	/// What the number keys take in hand until the player puts something else there.
	const TPair<const TCHAR*, const TCHAR*> Bar[] = {
		{TEXT("machine"), TEXT("hearth")}, {TEXT("machine"), TEXT("shaping_bench")}, {TEXT("line"), TEXT("belt_1")},
		{TEXT("junction"), TEXT("splitter")}, {TEXT("junction"), TEXT("merger")}, {TEXT("line"), TEXT("lift_1")},
		{TEXT("structure"), TEXT("plank_floor")}, {TEXT("structure"), TEXT("timber_stairs")},
		{TEXT("structure"), TEXT("timber_wall")}, {TEXT("structure"), TEXT("timber_door")},
	};

	FString Why(int32 Reason)
	{
		switch (Reason)
		{
		case FF_TOO_FAR: return TEXT("Too far away");
		case FF_BLOCKED: return TEXT("Something is in the way");
		case FF_PORT_TAKEN: return TEXT("Already connected");
		case FF_WRONG_PORT: return TEXT("These two don't fit together");
		case FF_TOO_LONG: return TEXT("Too long for one piece");
		case FF_TOO_STEEP: return TEXT("Too steep");
		case FF_NOT_ENOUGH_ITEMS: return TEXT("Not enough materials");
		case FF_NO_ROOM: return TEXT("No room in the bag");
		case FF_NOT_UNLOCKED: return TEXT("Not discovered yet");
		case FF_TURNS_BACK: return TEXT("It would run back over itself");
		case FF_NOT_POSSIBLE_HERE: return TEXT("Needs something to stand on");
		case FF_NOT_YOURS: return TEXT("Belongs to another team");
		default: return TEXT("Not possible here");
		}
	}

	/// The key of an action as it is set now.
	FString Key(const TCHAR* Action)
	{
		return FFKeys::Of(Action).GetDisplayName(false).ToString();
	}

	uint32 ListOf(const FString& Kind)
	{
		return Kind == TEXT("machine") ? FF_MACHINE
			: Kind == TEXT("structure") ? FF_STRUCTURE
			: Kind == TEXT("line") || Kind == TEXT("junction") ? FF_TRANSPORT
			: Kind == TEXT("remove") ? FF_REMOVER
			: Kind == TEXT("copy") ? FF_COPIER : FF_NOTHING;
	}

	/// Only what is built can go on a number.
	bool IsPlaced(const FString& Kind)
	{
		return Kind == TEXT("machine") || Kind == TEXT("structure") || Kind == TEXT("line") || Kind == TEXT("junction");
	}

	bool IsLine(uint32 Sort)
	{
		return Sort == FF_BELT || Sort == FF_LIFT || Sort == FF_PIPE || Sort == FF_SHAFT;
	}

	FfPoint Point(const FVector& V)
	{
		// The other way round than FFPlace::FromMetres.
		return {V.Y / 100.0, V.Z / 100.0, V.X / 100.0};
	}

	FRotator Quarters(uint32 Turn)
	{
		return FRotator(0.0, 90.0 * Turn, 0.0);
	}

	/// Half of what a thing fills, before turning.
	FVector Half(const FfPos& Extent)
	{
		return FFPlace::Vector(Extent) / 2.0;
	}
}

void AFFHands::FSketch::Rod(const FVector& From, const FVector& To, double Width)
{
	const FVector Along = To - From;
	const double Length = Along.Size();
	if (Length < 0.1)
	{
		return;
	}
	// The engine's cube is 1 m wide. A little longer, so that corners close.
	Rods.Emplace(FRotationMatrix::MakeFromX(Along).ToQuat(), (From + To) / 2.0, FVector(Length + Width, Width, Width) / 100.0);
	Numbers.Append({Colour.R, Colour.G, Colour.B, Colour.A});
}

void AFFHands::FSketch::Box(const FTransform& Where, const FVector& Size)
{
	// `Where` is the middle of the floor.
	const auto Corner = [&](int32 I)
	{
		return Where.TransformPosition(FVector(I & 1 ? Size.X : -Size.X, I & 2 ? Size.Y : -Size.Y, I & 4 ? 2.0 * Size.Z : 0.0));
	};
	for (int32 I = 0; I < 8; ++I)
	{
		for (const int32 Side : {1, 2, 4})
		{
			if (!(I & Side))
			{
				// What touches the floor is stronger: it tells where the thing stands.
				Rod(Corner(I), Corner(I | Side), !(I & 4) && Side != 4 ? Thick : Thin);
			}
		}
	}
}

void AFFHands::FSketch::Line(TConstArrayView<FVector> Points, uint32 Sort)
{
	const double Side = Sort == FF_BELT || Sort == FF_LIFT ? 45.0 : Sort == FF_PIPE ? 22.0 : 8.0;
	for (int32 I = 1; I < Points.Num(); ++I)
	{
		const FVector Along = Points[I] - Points[I - 1];
		const double Length = Along.Size();
		if (Length < 1.0)
		{
			continue;
		}
		const FVector Way = Along / Length;
		const FVector Across = (FMath::Abs(Way.Z) > 0.99 ? FVector::RightVector : FVector::CrossProduct(FVector::UpVector, Way).GetSafeNormal()) * Side;
		Rod(Points[I - 1] + Across, Points[I] + Across, Thick);
		Rod(Points[I - 1] - Across, Points[I] - Across, Thick);
		const int32 Ties = FMath::Max(1, FMath::RoundToInt32(Length / 50.0));
		for (int32 Tie = 0; Tie <= Ties; ++Tie)
		{
			const FVector At = Points[I - 1] + Along * (double(Tie) / Ties);
			Rod(At - Across, At + Across, Thin);
		}
	}
}

void AFFHands::FSketch::Arrow(const FVector& From, const FVector& Way)
{
	const FVector Tip = From + Way * 60.0;
	const FVector Side = FVector::CrossProduct(FMath::Abs(Way.Z) > 0.9 ? FVector::ForwardVector : FVector::UpVector, Way) * 16.0;
	Rod(From, Tip, Thick);
	Rod(Tip, Tip - Way * 20.0 + Side, Thick);
	Rod(Tip, Tip - Way * 20.0 - Side, Thick);
}

void AFFHands::FSketch::Ring(const FVector& Middle)
{
	constexpr int32 Sides = 12;
	const auto At = [&Middle](int32 I)
	{
		const double Angle = UE_DOUBLE_TWO_PI * I / Sides;
		return Middle + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0) * 55.0;
	};
	for (int32 I = 0; I < Sides; ++I)
	{
		Rod(At(I), At(I + 1), Thick);
	}
}

AFFHands::AFFHands()
{
	PrimaryActorTick.bCanEverTick = false;
	Rods = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Rods"));
	RootComponent = Rods;
	Rods->SetMobility(EComponentMobility::Movable);
	Rods->SetNumCustomDataFloats(4);
	Rods->SetCastShadow(false);
	Rods->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rods->SetVisibility(false);
	Flash = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Rods);
	Flash->SetUsingAbsoluteLocation(true);
	Flash->SetUsingAbsoluteRotation(true);
	Flash->SetUsingAbsoluteScale(true);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetNumCustomDataFloats(4);
	Flash->SetCastShadow(false);
	Flash->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flash->SetVisibility(false);
	for (const TPair<const TCHAR*, const TCHAR*>& Slot : Bar)
	{
		Now.Slots.Emplace(Slot.Key, Slot.Value);
	}
}

void AFFHands::BeginPlay()
{
	Super::BeginPlay();
	UMaterialInterface* Line = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Made/Player/M_Line.M_Line"), nullptr, LOAD_NoWarn);
	if (!Line)
	{
		UE_LOG(LogFFLink, Error, TEXT("M_Line is missing: run unreal/make.py assets player. Nothing shows where something will be built."));
		return;
	}
	Rods->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Rods->SetMaterial(0, Line);
	Flash->SetStaticMesh(Rods->GetStaticMesh());
	Flash->SetMaterial(0, Line);
}

const FfBuildable* AFFHands::Buildable(uint32 List, int32 Id) const
{
	const FfBuildable* const* Found = Kinds.Find({List, Id});
	return Found ? *Found : nullptr;
}

TPair<FString, FString> AFFHands::Words(uint32 List, int32 Id) const
{
	if (List == FF_REMOVER)
	{
		return {TEXT("remove"), FString()};
	}
	if (List == FF_COPIER || List == FF_SECTION)
	{
		return {List == FF_COPIER ? TEXT("copy") : TEXT("section"), FString()};
	}
	const FfBuildable* Kind = Buildable(List, Id);
	if (!Kind)
	{
		return {};
	}
	const TCHAR* Word = List == FF_MACHINE ? TEXT("machine")
		: List == FF_STRUCTURE ? TEXT("structure")
		: IsLine(Kind->sort) ? TEXT("line") : TEXT("junction");
	return {Word, UTF8_TO_TCHAR(Kind->key)};
}

void AFFHands::Hold(UFFLinkSubsystem& Game, const FString& Kind, const FString& Id)
{
	if (FfClient* Client = Game.Client())
	{
		const uint32 List = ListOf(Kind);
		const bool bThing = List != FF_NOTHING && List != FF_REMOVER && List != FF_COPIER;
		Game.Library().hold(Client, List, bThing ? Game.Library().find(Client, List, TCHAR_TO_UTF8(*Id)) : 0);
	}
}

void AFFHands::ReadBar(UFFLinkSubsystem& Game)
{
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Bar)); ++I)
	{
		Now.Slots[I] = {Bar[I].Key, Bar[I].Value};
		FString Text, Kind, Id;
		// The file can hold anything, and a thing can be gone in this version.
		if (!GConfig->GetString(KeptBar, *FString::Printf(TEXT("Slot%d"), I), Text, GGameUserSettingsIni)
			|| !Text.Split(TEXT(":"), &Kind, &Id) || !IsPlaced(Kind))
		{
			continue;
		}
		const uint32 List = ListOf(Kind);
		const TPair<FString, FString> Found = Words(List, Game.Library().find(Game.Client(), List, TCHAR_TO_UTF8(*Id)));
		if (Found.Key == Kind && Found.Value == Id)
		{
			Now.Slots[I] = Found;
		}
	}
}

void AFFHands::Pin(UFFLinkSubsystem& Game, uint32 SlotsHeld)
{
	if (!(SlotsHeld & (1u << Pinning)))
	{
		Pinning = INDEX_NONE;
		return;
	}
	if (Clock - PinningSince < PinAfter)
	{
		return;
	}
	if (IsPlaced(HeldBefore.Key))
	{
		Now.Slots[Pinning] = HeldBefore;
		GConfig->SetString(KeptBar, *FString::Printf(TEXT("Slot%d"), Pinning),
			*(HeldBefore.Key + TEXT(":") + HeldBefore.Value), GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
		// The key went down as a tap would: back to what was in hand.
		Hold(Game, HeldBefore.Key, HeldBefore.Value);
		Say(FString::Printf(TEXT("On key %d now"), (Pinning + 1) % 10), false);
	}
	Pinning = INDEX_NONE;
}

void AFFHands::Remember(UFFLinkSubsystem& Game, const FfFrame& Frame)
{
	if (KindsOf != Game.Client())
	{
		KindsOf = Game.Client();
		Kinds.Empty();
		Standing.Empty();
		Dug = -1;
		Names.Empty();
		if (const FfCatalogue* All = Game.Library().catalogue(Game.Client()))
		{
			for (const FfBuildable& Kind : MakeArrayView(All->buildables, All->buildable_count))
			{
				Kinds.Add({Kind.list, Kind.id}, &Kind);
			}
		}
		ReadBar(Game);
	}
	for (const uint32 Entity : MakeArrayView(Frame.gone, Frame.gone_count))
	{
		Standing.Remove(Entity);
	}
	for (const FfBuilt& Built : MakeArrayView(Frame.built, Frame.built_count))
	{
		FStanding& One = Standing.Add(Built.entity, {Built.list, Built.id, Built.turn, FFPlace::Vector(Built.pos), {}});
		for (const FfPos& Place : MakeArrayView(Built.points, Built.point_count))
		{
			One.Points.Add(FFPlace::Vector(Place));
		}
	}
	Parcels.Reset();
	for (const FfParcel& Parcel : MakeArrayView(Frame.parcels, Frame.parcel_count))
	{
		Parcels.Add(Parcel.entity);
	}
	for (const FfNote& Note : MakeArrayView(Frame.notes, Frame.note_count))
	{
		if (Note.what == FF_REFUSED)
		{
			const TCHAR* Home = nullptr;
			if (HomeWish != 0 && Note.number == HomeWish)
			{
				Home = Note.why == FF_NOT_POSSIBLE_HERE ? TEXT("The stone only calls raiders: once in a raid, and not with a key part")
					: Note.why == FF_NO_SUCH_THING ? TEXT("Your team has no Homing Stone at home")
					: Note.why == FF_BUSY ? TEXT("Stand still, with your sword put away")
					: nullptr;
			}
			// Pressing again while the stone is at work changes nothing and needs no word.
			if (!(Home && Note.why == FF_BUSY && HomeAt > Clock))
			{
				Say(Home ? FString(Home) : Why(Note.why), true);
			}
		}
		else if (Note.what == FF_HOMING_BEGUN)
		{
			HomeAt = Clock + Note.amount;
			SaidUntil = Clock;
		}
		else if (Note.what == FF_HOMING_BROKEN)
		{
			HomeAt = 0.0;
			Say(TEXT("The way home broke off"), true);
		}
		else if (Note.what == FF_CAME_HOME)
		{
			HomeAt = 0.0;
			Say(TEXT("Home"), false);
		}
		else
		{
			Hear(Game, Frame, Note);
		}
	}
}

void AFFHands::Follow(UFFLinkSubsystem& Game, const FVector& Eyes, const FVector& Way, const FFFFingers& Fingers, double Seconds, bool bAway)
{
	const FfFrame* Frame = Game.Frame();
	if (!Frame)
	{
		return;
	}
	Clock += Seconds;
	const FFFHandsShown Before = Now;
	Remember(Game, *Frame);
	DigLine = Digging(Game, *Frame);

	if (!bAway && Now.Slots.IsValidIndex(Fingers.Slot))
	{
		// A tap acts at once. What was in hand is kept in mind, in case the key stays down.
		Pinning = Fingers.Slot;
		PinningSince = Clock;
		HeldBefore = Now.Held;
		const TPair<FString, FString>& Slot = Now.Slots[Fingers.Slot];
		const uint32 List = ListOf(Slot.Key);
		Game.Library().swap(Game.Client(), List, Game.Library().find(Game.Client(), List, TCHAR_TO_UTF8(*Slot.Value)));
	}
	if (Pinning != INDEX_NONE)
	{
		Pin(Game, bAway ? 0 : Fingers.SlotsHeld);
	}
	ShakeSide = FVector::CrossProduct(FVector::UpVector, Way).GetSafeNormal();

	FfFingers Down = {};
	Down.size = sizeof(Down);
	Down.held = Fingers.Held;
	Down.pressed = Fingers.Pressed;
	Down.raise = Fingers.Raise;
	Down.seconds = Seconds;
	Down.away = bAway;
	const FfPoint From = Point(Eyes), Towards = Point(Way);
	const FfHands* Hands = Game.Library().hands(Game.Client(), &From, &Towards, &Down);
	if (!Hands)
	{
		return;
	}
	Now.Held = Words(Hands->list, Hands->id);
	Now.TakingAway = Hands->removing;
	Feel(*Hands);
	Tell(Game, *Hands, bAway);
	if (Hands->use_would == FF_USE_GATHER)
	{
		if (const FfLand* Land = Game.Library().land(Game.Client()))
		{
			for (const FfOre& Ore : MakeArrayView(Land->ores, Land->ore_count))
			{
				if (Ore.number == Hands->look->ore)
				{
					Dug = Ore.item;
				}
			}
		}
	}
	Help(Game, *Frame, *Hands);
	Draw(*Hands, Seconds);
	FadeFlash();
	if (!(Now == Before))
	{
		OnShown.Broadcast(Now);
	}
}

void AFFHands::Feel(const FfHands& Hands)
{
	for (const FfFelt& Felt : MakeArrayView(Hands.felt, Hands.felt_count))
	{
		switch (Felt.what)
		{
		case FF_FELT_USES:
			// A parcel is looked into like a chest.
			if (Parcels.Contains(Felt.entity))
			{
				Opened = Felt.entity;
				OpenedAt = Clock;
				bScreenCame = false;
				OnUse.Broadcast(TEXT("chest"), Felt.entity);
			}
			else if (const FStanding* One = Standing.Find(Felt.entity))
			{
				const FfBuildable* Kind = Buildable(One->List, One->Id);
				// These are junctions, but have something to set or to tell.
				if (Kind && (One->List == FF_MACHINE || (One->List == FF_TRANSPORT && (Kind->sort == FF_SORTER || Kind->sort == FF_CLUTCH || Kind->sort == FF_PUMP))))
				{
					Opened = Felt.entity;
					OpenedAt = Clock;
					bScreenCame = false;
					OnUse.Broadcast(Kind->sort == FF_STORAGE ? TEXT("chest") : TEXT("machine"), Felt.entity);
				}
			}
			else
			{
				// What isn't built is a horse or a hand cart: its bags open like a chest.
				Opened = Felt.entity;
				OpenedAt = Clock;
				bScreenCame = false;
				OnUse.Broadcast(TEXT("chest"), Felt.entity);
			}
			break;
		case FF_FELT_REFUSES:
			Say(Why(Felt.why), true);
			ShookAt = Clock;
			break;
		case FF_FELT_STRIKES:
			StartFlash();
			break;
		case FF_FELT_FINE:
			Say(Felt.on ? TEXT("Fine grid") : TEXT("Normal grid"), false);
			break;
		case FF_FELT_ONLY_SAME:
			Say(Felt.on ? TEXT("Only the same kind") : TEXT("Everything"), false);
			break;
		case FF_FELT_COPIED:
			Say(FString::Printf(TEXT("%u copied  ·  click to build it again"), Felt.on), false);
			break;
		case FF_FELT_UNDONE:
			Say(Felt.on ? TEXT("Taken back") : TEXT("Nothing to take back"), !Felt.on);
			break;
		case FF_FELT_REDONE:
			Say(Felt.on ? TEXT("Done again") : TEXT("Nothing to do again"), !Felt.on);
			break;
		default:
			break;
		}
	}
}

void AFFHands::Tell(UFFLinkSubsystem& Game, const FfHands& Hands, bool bAway)
{
	// The screen comes a moment after the hand has reached out, or not at all.
	bScreenCame |= bAway;
	if (!bAway && (bScreenCame || Clock - OpenedAt > 0.5))
	{
		Opened = 0;
	}
	FFFDoing& Doing = Game.Doing;
	Doing.What = Opened ? FFFDoing::EWhat::Uses
		: Hands.list == FF_NOTHING ? FFFDoing::EWhat::Nothing
		: Hands.list == FF_REMOVER ? FFFDoing::EWhat::TakesAway
								   : FFFDoing::EWhat::Builds;
	Doing.Kind = Now.Held.Key;
	Doing.Id = Now.Held.Value;
	Doing.Progress = Hands.removing;
	Doing.Entity = Opened;
	for (const FfFelt& Felt : MakeArrayView(Hands.felt, Hands.felt_count))
	{
		Doing.Strikes += Felt.what == FF_FELT_STRIKES ? 1 : 0;
		Doing.Touches += Felt.what == FF_FELT_USES ? 1 : 0;
	}
}

void AFFHands::GoHome(UFFLinkSubsystem& Game)
{
	FfWish Wish = {};
	Wish.size = sizeof(Wish);
	Wish.what = FF_USE_HOMING_STONE;
	HomeWish = Game.Send(Wish);
}

void AFFHands::CallHorse(UFFLinkSubsystem& Game)
{
	FfWish Wish = {};
	Wish.size = sizeof(Wish);
	Wish.what = FF_CALL_HORSE;
	Game.Send(Wish);
}

FString AFFHands::Digging(UFFLinkSubsystem& Game, const FfFrame& Frame) const
{
	const FfCatalogue* All = Game.Library().catalogue(Game.Client());
	if (Frame.me.doing != FF_GATHERING || !All || Dug < 0 || Dug >= int32(All->item_count))
	{
		return FString();
	}
	uint32 Held = 0;
	for (const FfStack& Stack : MakeArrayView(Frame.slots, Frame.slot_count))
	{
		Held += Stack.item == Dug ? Stack.amount : 0;
	}
	return FString::Printf(TEXT("Gathering %s  ·  %u in the bag  ·  walk to stop"), UTF8_TO_TCHAR(All->items[Dug].name), Held);
}

void AFFHands::Hear(UFFLinkSubsystem& Game, const FfFrame& Frame, const FfNote& Note)
{
	const bool bOwn = int64(Note.player) == Frame.me.player;
	if (Note.what == FF_JOINED && Note.text)
	{
		const FString& Name = Names.Add(Note.player, UTF8_TO_TCHAR(Note.text));
		if (!bOwn)
		{
			Say(FString::Printf(TEXT("%s joined"), *Name), false);
		}
		return;
	}
	if (Note.what == FF_LEFT && !bOwn)
	{
		const FString* Name = Names.Find(Note.player);
		Say(FString::Printf(TEXT("%s left"), Name ? **Name : TEXT("A player")), false);
		return;
	}
	if (Note.what == FF_FINISHED)
	{
		Say(TEXT("Seven minutes later it's noon. The great clock runs."), false);
		return;
	}
	const FfCatalogue* All = Game.Library().catalogue(Game.Client());
	const FString Item = All && Note.item >= 0 && Note.item < int32(All->item_count)
		? FString(UTF8_TO_TCHAR(All->items[Note.item].name)) : FString(TEXT("something"));
	switch (Note.what)
	{
	case FF_SIGNED_UP: Say(FString::Printf(TEXT("Raid at %02d:00: %u of %u agreed"), Note.item, Note.amount, Note.number), false); return;
	case FF_SIGN_UP_CLOSED:
		// Printf takes only a text that is written out, so one call for each.
		Say(Note.amount ? FString::Printf(TEXT("The raid at %02d:00 is on"), Note.item)
			: FString::Printf(TEXT("Too few for the raid at %02d:00"), Note.item), false);
		return;
	case FF_NO_RAID: Say(FString::Printf(TEXT("Nobody to raid at %02d:00"), Note.item), false); return;
	case FF_TRIP_OVER: Say(Note.amount ? TEXT("You made it home with what you carried") : TEXT("Lost out there. What you carried is gone"), !Note.amount); return;
	case FF_DANGER:
		Say(Note.item ? TEXT("Guards are coming for what you found!") : Note.amount > 1
			? TEXT("What you carry draws the guards. Some will come") : TEXT("The guards look out for you now"), Note.item || Note.amount > 1);
		return;
	case FF_RAID_STARTED: Say(Note.amount ? TEXT("Raiders are coming!") : TEXT("The raid has started"), Note.amount != 0); return;
	case FF_RAID_ENDED: Say(Note.amount ? TEXT("The raid is over") : TEXT("The raid is over and did not count"), false); return;
	case FF_WALL_ATTACKED: Say(TEXT("A wall is under attack"), true); return;
	case FF_WALL_BROKEN: Say(TEXT("A wall is broken"), false); return;
	case FF_PART_STOLEN: Say(FString::Printf(TEXT("Your %s has been taken!"), *Item), true); return;
	case FF_PART_DROPPED: Say(TEXT("A key part lies on the ground"), false); return;
	case FF_PART_BACK: Say(TEXT("The key part is back in its machine"), false); return;
	case FF_PART_LOST: Say(FString::Printf(TEXT("The %s was carried off"), *Item), true); return;
	case FF_ALARM_RANG:
		Say(Note.amount ? FString::Printf(TEXT("Alarm! %u raiders seen"), Note.amount) : FString(TEXT("Alarm!")), true);
		return;
	case FF_IN_SACK: Say(FString::Printf(TEXT("In the sack: %u × %s"), Note.amount, *Item), false); return;
	case FF_TOOL_BEATEN: Say(TEXT("It is out of order now"), false); return;
	case FF_WAS_FALSE: Say(TEXT("That was a false key part"), true); return;
	case FF_WAS_REAL: Say(TEXT("This machine is real"), false); return;
	default: break;
	}
	if (!All || Note.item < 0)
	{
		return;
	}
	const int32 Count = Note.what == FF_UNLOCKED ? int32(All->unlock_count)
		: Note.what == FF_STAGE_REACHED ? int32(All->stage_count)
		: Note.what == FF_CRAFTED ? int32(All->item_count)
		: 0;
	if (Note.item >= Count)
	{
		return;
	}
	if (Note.what == FF_UNLOCKED)
	{
		Say(FString::Printf(TEXT("Discovered: %s"), UTF8_TO_TCHAR(All->unlocks[Note.item].name)), false);
	}
	else if (Note.what == FF_STAGE_REACHED)
	{
		Say(FString::Printf(TEXT("New stage: %s"), UTF8_TO_TCHAR(All->stages[Note.item].name)), false);
	}
	else
	{
		Say(FString::Printf(TEXT("Made %u × %s"), Note.amount, UTF8_TO_TCHAR(All->items[Note.item].name)), false);
	}
}

void AFFHands::Say(const FString& Text, bool bBad)
{
	Now.Hint = Text;
	Now.bHintIsBad = bBad;
	SaidUntil = Clock + SaidFor;
}

FString AFFHands::Lacking(UFFLinkSubsystem& Game, const FfFrame& Frame, const FfLook& Look) const
{
	const FfCatalogue* All = Game.Library().catalogue(Game.Client());
	if (!All || Look.cost_count == 0)
	{
		return FString();
	}
	// Of all that is planned, only what the bag lacks.
	TArray<FString> Parts;
	for (const FfStack& Cost : MakeArrayView(Look.cost, Look.cost_count))
	{
		if (Cost.item < 0 || Cost.item >= int32(All->item_count))
		{
			continue;
		}
		uint32 Held = 0;
		for (const FfStack& Stack : MakeArrayView(Frame.slots, Frame.slot_count))
		{
			Held += Stack.item == Cost.item ? Stack.amount : 0;
		}
		if (Held < Cost.amount)
		{
			Parts.Add(FString::Printf(TEXT("%u %s (%u in the bag)"), Cost.amount, UTF8_TO_TCHAR(All->items[Cost.item].name), Held));
		}
	}
	if (Parts.IsEmpty())
	{
		return FString();
	}
	return TEXT("Needs ") + FString::Join(Parts, TEXT(", ")) + TEXT("  ·  look at a chest to fetch them");
}

void AFFHands::Help(UFFLinkSubsystem& Game, const FfFrame& Frame, const FfHands& Hands)
{
	if (Clock < SaidUntil)
	{
		return;
	}
	const FfLook& Look = *Hands.look;
	Now.Hint.Reset();
	Now.bHintIsBad = false;
	if (HomeAt > Clock)
	{
		Now.Hint = FString::Printf(TEXT("Going home in %d s  ·  stand still"), FMath::CeilToInt32(HomeAt - Clock));
		return;
	}
	if (Hands.use_would == FF_USE_FETCH)
	{
		Now.Hint = FString::Printf(TEXT("%s  take what you still need for this out of the chest"), *Key(TEXT("interact")));
		return;
	}
	const int32 Left = int32(Hands.left_count + Hands.going_count);
	if ((Hands.list == FF_NOTHING || Hands.list == FF_SECTION) && Left > 0 && Hands.left_why != FF_OK)
	{
		Now.Hint = FString::Printf(TEXT("%d still to come  ·  %s"), Left, *Why(Hands.left_why));
		if (Hands.list == FF_NOTHING)
		{
			Now.Hint += FString::Printf(TEXT("  ·  %s leaves them"), *Key(TEXT("build_cancel")));
		}
		return;
	}
	if (Hands.list == FF_COPIER)
	{
		Now.Hint = Look.marked_count > 0
			? FString::Printf(TEXT("Copies %d  ·  Pull to choose an area  ·  %s adds more  ·  %s takes them away"),
				int32(Look.marked_count), *Key(TEXT("build_many")), *Key(TEXT("build_remove")))
			: TEXT("Click something to copy it, or pull over an area");
		return;
	}
	if (Hands.list == FF_NOTHING)
	{
		if (!DigLine.IsEmpty())
		{
			Now.Hint = DigLine;
			return;
		}
		const TCHAR* Use = Hands.use_would == FF_USE_OPEN ? TEXT("open")
			: Hands.use_would == FF_USE_GATHER ? TEXT("gather by hand  ·  stand still")
			: Hands.use_would == FF_USE_GET_ON ? TEXT("get on  ·  click: what it carries")
			: Hands.use_would == FF_USE_GET_OFF ? TEXT("get off")
			: Hands.use_would == FF_USE_STEAL ? TEXT("take the key part")
			: Hands.use_would == FF_USE_STRIKE ? TEXT("strike  ·  press again for each blow")
			: Hands.use_would == FF_USE_DROP ? TEXT("put the key part down")
			: Hands.use_would == FF_USE_PICK_UP ? TEXT("take up the key part")
			: Hands.use_would == FF_USE_BEAT ? TEXT("work on it with your raid tool")
			: Hands.use_would == FF_USE_CLIMB ? TEXT("climb over with your hook  ·  look level to strike")
			: Hands.use_would == FF_USE_ROB ? TEXT("rob the cart")
			: Hands.use_would == FF_USE_REPAIR ? TEXT("mend")
			: Hands.use_would == FF_USE_DECOY ? TEXT("put in the false key part")
			: Hands.use_would == FF_USE_LEAVE ? TEXT("leave from here, or take the stairs  ·  stand still")
			: Hands.use_would == FF_USE_LOOT ? TEXT("take what is in the chest")
			: Hands.use_would == FF_USE_TAKE ? TEXT("take the goods off the belt")
			: nullptr;
		if (Use)
		{
			Now.Hint = FString::Printf(TEXT("%s  %s"), *Key(TEXT("interact")), Use);
			return;
		}
		if (Standing.IsEmpty())
		{
			Now.Hint = FString::Printf(TEXT("%s %s %s %s walk  ·  %s jump  ·  %s run  ·  1 to 0 build  ·  %s everything to build"),
				*Key(TEXT("move_forward")), *Key(TEXT("move_left")), *Key(TEXT("move_back")), *Key(TEXT("move_right")),
				*Key(TEXT("jump")), *Key(TEXT("sprint")), *Key(TEXT("build_menu")));
		}
		return;
	}
	if (Hands.list == FF_REMOVER)
	{
		Now.Hint = TEXT("Hold the button to take away");
		if (Look.marked_count > 1)
		{
			Now.Hint += FString::Printf(TEXT("  ·  %d"), int32(Look.marked_count));
		}
		else if (Look.marked_count == 0)
		{
			Now.Hint += TEXT("  ·  pull over the ground to mark an area");
		}
		Now.Hint += FString::Printf(TEXT("  ·  %s picks more  ·  %s done"), *Key(TEXT("build_many")), *Key(TEXT("build_remove")));
		return;
	}
	if (Look.ghost == FF_NO_GHOST)
	{
		return;
	}
	if (Look.why != FF_OK)
	{
		const FString Missing = Look.why == FF_NOT_ENOUGH_ITEMS ? Lacking(Game, Frame, Look) : FString();
		Now.Hint = Missing.IsEmpty() ? Why(Look.why) : Missing;
		Now.bHintIsBad = true;
	}
	else if (Look.ghost == FF_GHOST_LINE)
	{
		if (Look.point_count < 2)
		{
			Now.Hint = TEXT("Click an opening to start, or a slower belt to replace it  ·  pull over an area to replace all of them");
			return;
		}
		if (Look.ready && !Look.from.entity)
		{
			// Over a belt that stands: it is laid anew.
			Now.Hint = FString::Printf(TEXT("Click to replace this one  ·  %s the whole line"), *Key(TEXT("build_many")));
			return;
		}
		double Length = 0.0;
		for (size_t I = 1; I < Look.point_count; ++I)
		{
			Length += FVector::Dist(FFPlace::Vector(Look.points[I - 1]), FFPlace::Vector(Look.points[I]));
		}
		Now.Hint = FString::Printf(TEXT("%s  ·  %.0f m"),
			Look.ready ? TEXT("Click to connect") : TEXT("Click an opening, or the ground for a corner"), Length / 100.0);
	}
	else if (Look.ghost == FF_GHOST_MARK && Hands.list == FF_TRANSPORT && Look.point_count == 2)
	{
		Now.Hint = FString::Printf(TEXT("Let go to lay %d anew"), int32(Look.marked_count));
	}
	else if (Look.ghost == FF_GHOST_MARK)
	{
		// Belts that are laid anew, or machines that are set like the one in hand.
		Now.Hint = FString::Printf(TEXT("Click to change %d  ·  %s takes all that belong together"),
			int32(Look.marked_count), *Key(TEXT("build_many")));
	}
	else if (Hands.kept)
	{
		Now.Hint = FString::Printf(TEXT("Arrows and %s / %s move it  ·  %s lets go"),
			*Key(TEXT("build_raise")), *Key(TEXT("build_lower")), *Key(TEXT("build_lock")));
	}
	else if (Look.point_count > 1)
	{
		Now.Hint = FString::Printf(TEXT("%d pieces%s"), int32(Look.point_count),
			Look.list == FF_STRUCTURE ? TEXT("") : TEXT("  ·  Wheel: closer or farther apart"));
	}
	else if (Look.ghost == FF_GHOST_SECTION && Hands.list != FF_SECTION)
	{
		Now.Hint = FString::Printf(TEXT("%d pieces, what fits joins by itself  ·  %s: only the thing  ·  Pull for a row, wheel for the room between"),
			int32(Look.piece_count), *Key(TEXT("build_many")));
	}
	else if (Look.ghost == FF_GHOST_SECTION)
	{
		Now.Hint = FString::Printf(TEXT("%d pieces  ·  Pull to repeat it  ·  %s turn  ·  %s keep in place  ·  Wheel height"),
			int32(Look.piece_count), *Key(TEXT("build_rotate")), *Key(TEXT("build_lock")));
	}
	else
	{
		Now.Hint = FString::Printf(TEXT("%s turn  ·  %s keep in place  ·  Wheel height  ·  %s fine grid"),
			*Key(TEXT("build_rotate")), *Key(TEXT("build_lock")), *Key(TEXT("build_grid")));
	}
}

void AFFHands::DrawPorts(FSketch& Sketch, const FfBuildable& Kind) const
{
	for (const FfOpening& Port : MakeArrayView(Kind.ports, Kind.port_count))
	{
		const FVector At = FFPlace::Vector(Port.pos);
		const FVector Way = FFPlace::Vector(Port.way).GetSafeNormal();
		Sketch.Colour = Port.out ? Out : Into;
		Sketch.Arrow(Port.out ? At + Way * 8.0 : At + Way * 68.0, Port.out ? Way : -Way);
	}
}

void AFFHands::DrawStanding(FSketch& Sketch, const FStanding& One) const
{
	const FfBuildable* Kind = Buildable(One.List, One.Id);
	if (!Kind)
	{
		return;
	}
	if (One.Points.Num() > 1)
	{
		Sketch.Line(One.Points, Kind->sort);
	}
	else
	{
		// A finger wider than the thing itself, or the lines would lie inside its walls.
		Sketch.Box(FTransform(Quarters(One.Turn), One.Place), Half(Kind->extent) + 2.0);
	}
}

void AFFHands::DrawPieces(FSketch& Sketch, TConstArrayView<FfPiece> Pieces, const FTransform& Place) const
{
	for (const FfPiece& Piece : Pieces)
	{
		if (Piece.point_count > 1)
		{
			TArray<FVector> Points;
			for (const FfPos& Corner : MakeArrayView(Piece.points, Piece.point_count))
			{
				Points.Add(Place.InverseTransformPosition(FFPlace::Vector(Corner)).GridSnap(0.1));
			}
			const FfBuildable* Kind = Buildable(Piece.list, Piece.id);
			Sketch.Line(Points, Kind ? Kind->sort : FF_BELT);
		}
		else
		{
			const FQuat Turn = Place.InverseTransformRotation(Quarters(Piece.turn).Quaternion());
			Sketch.Box(FTransform(Turn, Place.InverseTransformPosition(FFPlace::Vector(Piece.pos)).GridSnap(0.1)), Half(Piece.extent));
		}
	}
}

void AFFHands::Draw(const FfHands& Hands, double Seconds)
{
	const FfLook& Look = *Hands.look;
	FSketch Sketch;
	Sketch.Colour = Look.ghost == FF_GHOST_MARK && Hands.list == FF_REMOVER ? Going
		: Hands.list == FF_COPIER || Look.why == FF_OK ? Good : Bad;
	FTransform Place = FTransform::Identity;
	bool bGlides = false;
	const FfBuildable* Kind = Buildable(Look.list, Look.id);

	switch (Look.ghost)
	{
	case FF_GHOST_BLOCK:
		// A sketch in its own space, so that moving and turning it makes nothing anew.
		Place = FTransform(Quarters(Look.turn), FFPlace::Vector(Look.pos));
		bGlides = true;
		for (const FfPos& Piece : MakeArrayView(Look.points, Look.point_count))
		{
			Sketch.Box(FTransform(Place.InverseTransformPosition(FFPlace::Vector(Piece)).GridSnap(0.1)), Half(Look.extent));
		}
		if (Kind)
		{
			DrawPorts(Sketch, *Kind);
		}
		break;
	case FF_GHOST_LINE:
	{
		TArray<FVector> Points;
		for (const FfPos& Corner : MakeArrayView(Look.points, Look.point_count))
		{
			Points.Add(FFPlace::Vector(Corner));
		}
		if (Points.IsEmpty())
		{
			break;
		}
		// Relative to its start: single numbers are not exact enough so far from the middle.
		Place = FTransform(Points[0]);
		for (int32 I = Points.Num() - 1; I >= 0; --I)
		{
			Points[I] -= Points[0];
		}
		Sketch.Line(Points, Kind ? Kind->sort : FF_BELT);
		Sketch.Colour = Caught;
		if (Look.from.entity || Points.Num() == 1)
		{
			Sketch.Ring(Points[0]);
		}
		if (Look.to.entity)
		{
			Sketch.Ring(Points.Last());
		}
		break;
	}
	case FF_GHOST_SECTION:
		Place = FTransform(Quarters(Look.turn), FFPlace::Vector(Look.pos));
		bGlides = true;
		DrawPieces(Sketch, MakeArrayView(Look.pieces, Look.piece_count), Place);
		break;
	case FF_GHOST_MARK:
		if (Look.point_count == 2)
		{
			// The area pulled open so far, a hand above the ground.
			const FVector A = FFPlace::Vector(Look.points[0]), B = FFPlace::Vector(Look.points[1]) - A;
			Place = FTransform(A);
			const FVector Corners[] = {{0.0, 0.0, 10.0}, {B.X, 0.0, 10.0}, {B.X, B.Y, 10.0}, {0.0, B.Y, 10.0}};
			for (int32 I = 0; I < 4; ++I)
			{
				Sketch.Rod(Corners[I], Corners[(I + 1) % 4], Thick);
			}
		}
		for (const uint32 Entity : MakeArrayView(Look.marked, Look.marked_count))
		{
			if (const FStanding* One = Standing.Find(Entity))
			{
				if (Sketch.Rods.IsEmpty())
				{
					Place = FTransform(One->Place);
				}
				FStanding Near = *One;
				Near.Place -= Place.GetLocation();
				for (FVector& Corner : Near.Points)
				{
					Corner -= Place.GetLocation();
				}
				DrawStanding(Sketch, Near);
			}
		}
		break;
	default:
		break;
	}

	// Kept for the flash: the click that places it comes in a later frame.
	const bool bWouldPlace = Look.ready && Look.why == FF_OK
		&& (Look.ghost == FF_GHOST_BLOCK || Look.ghost == FF_GHOST_LINE || Look.ghost == FF_GHOST_SECTION);
	LastGhost = bWouldPlace ? Sketch : FSketch();
	LastPlace = Place;

	// What is still to come stands still, so nothing glides while it is there.
	if (Hands.left_count > 0 || Hands.going_count > 0)
	{
		if (Sketch.Rods.IsEmpty())
		{
			Place = FTransform(Hands.left_count > 0 ? FFPlace::Vector(Hands.left[0].pos) : GetActorLocation());
		}
		bGlides = false;
		Sketch.Colour = Coming;
		// The next ones only: drawing hundreds anew in every frame costs too much.
		DrawPieces(Sketch, MakeArrayView(Hands.left, FMath::Min<size_t>(Hands.left_count, 100)), Place);
		Sketch.Colour = Going;
		for (const uint32 Entity : MakeArrayView(Hands.going, Hands.going_count))
		{
			if (const FStanding* One = Standing.Find(Entity))
			{
				FStanding Near = *One;
				Near.Place = Place.InverseTransformPosition(Near.Place);
				Near.Turn = uint32(FMath::RoundToInt32(Place.InverseTransformRotation(Quarters(Near.Turn).Quaternion()).Rotator().Yaw / 90.0) + 4) % 4;
				for (FVector& Corner : Near.Points)
				{
					Corner = Place.InverseTransformPosition(Corner);
				}
				DrawStanding(Sketch, Near);
			}
		}
	}

	const double Shaken = (Clock - ShookAt) / ShakeFor;
	if (Shaken < 1.0)
	{
		const double Aside = ShakeFar * (1.0 - Shaken) * FMath::Sin(Shaken * ShakeSwings * UE_DOUBLE_PI);
		const FVector Off = Place.InverseTransformVectorNoScale(ShakeSide) * Aside;
		for (FTransform& Rod : Sketch.Rods)
		{
			Rod.AddToTranslation(Off);
		}
	}

	const bool bWas = bVisible;
	bVisible = !Sketch.Rods.IsEmpty();
	if (bVisible != bWas)
	{
		Rods->SetVisibility(bVisible);
	}
	if (!bVisible)
	{
		return;
	}

	const FTransform Old = GetActorTransform();
	if (bGlides && bWas && FVector::Dist(Old.GetLocation(), Place.GetLocation()) < GlideMost)
	{
		const double Part = 1.0 - FMath::Exp(-Seconds / Glide);
		SetActorLocationAndRotation(FMath::Lerp(Old.GetLocation(), Place.GetLocation(), Part),
			FQuat::Slerp(Old.GetRotation(), Place.GetRotation(), Part));
	}
	else
	{
		SetActorLocationAndRotation(Place.GetLocation(), Place.GetRotation());
	}

	TArray<float> Same = Sketch.Numbers;
	for (const FTransform& Rod : Sketch.Rods)
	{
		const FVector3f At(Rod.GetLocation()), Size(Rod.GetScale3D());
		const FQuat4f Turn(Rod.GetRotation());
		Same.Append({At.X, At.Y, At.Z, Size.X, Turn.X, Turn.Y, Turn.Z, Turn.W});
	}
	if (Same == Drawn)
	{
		return;
	}
	Drawn = MoveTemp(Same);
	Rods->ClearInstances();
	Rods->AddInstances(Sketch.Rods, false);
	for (int32 I = 0; I < Sketch.Rods.Num(); ++I)
	{
		Rods->SetCustomData(I, MakeArrayView(&Sketch.Numbers[I * 4], 4), I == Sketch.Rods.Num() - 1);
	}
}

void AFFHands::StartFlash()
{
	if (LastGhost.Rods.IsEmpty())
	{
		return;
	}
	// Around its own middle, so that a long row swells evenly.
	FBox Around(ForceInit);
	for (const FTransform& Rod : LastGhost.Rods)
	{
		Around += Rod.GetLocation();
	}
	const FVector Middle = Around.GetCenter();
	TArray<FTransform> Centred = LastGhost.Rods;
	for (FTransform& Rod : Centred)
	{
		Rod.AddToTranslation(-Middle);
	}
	Flash->ClearInstances();
	Flash->AddInstances(Centred, false);
	Flash->SetWorldLocationAndRotation(LastPlace.TransformPosition(Middle), LastPlace.GetRotation());
	// Its colours stay here, to be made brighter and fainter frame by frame.
	FlashColours = LastGhost.Numbers;
	FlashedAt = Clock;
	// One flash for one placing.
	LastGhost = FSketch();
}

void AFFHands::FadeFlash()
{
	const double Part = (Clock - FlashedAt) / FlashFor;
	const bool bOn = FlashedAt >= 0.0 && Part < 1.0;
	Flash->SetVisibility(bOn);
	if (!bOn)
	{
		return;
	}
	Flash->SetWorldScale3D(FVector(1.0 + FlashSwell * FMath::Sin(Part * UE_DOUBLE_HALF_PI)));
	const int32 Count = FlashColours.Num() / 4;
	for (int32 I = 0; I < Count; ++I)
	{
		const float Bright[4] = {FlashColours[I * 4] * 2.f, FlashColours[I * 4 + 1] * 2.f, FlashColours[I * 4 + 2] * 2.f, float(1.0 - Part)};
		Flash->SetCustomData(I, MakeArrayView(Bright, 4), I == Count - 1);
	}
}
