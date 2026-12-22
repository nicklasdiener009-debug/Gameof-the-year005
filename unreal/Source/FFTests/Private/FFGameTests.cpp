#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FFLinkSubsystem.h"
#include "FFPlayerController.h"
#include "Materials/Material.h"
#include "Misc/AutomationTest.h"

#if WITH_AUTOMATION_TESTS

// They look at the running game: tools/unreal-check starts it with the yard and these tests.
namespace
{
	constexpr auto Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	/// The yard may still be loading.
	constexpr double Patience = 120.0;

	AFFPlayerController* Player()
	{
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (World && World->IsGameWorld() && World->HasBegunPlay())
			{
				return Cast<AFFPlayerController>(World->GetFirstPlayerController());
			}
		}
		return nullptr;
	}

	UFFLinkSubsystem* Link(const AFFPlayerController* Who)
	{
		return Who && Who->GetGameInstance() ? Who->GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr;
	}

	/// Asks once a frame until it is so. Fails, and says for what it waited, after so many seconds.
	class FUntil : public IAutomationLatentCommand
	{
	public:
		FUntil(FAutomationTestBase* InTest, const TCHAR* InWhat, double InSeconds, TFunction<bool()> InSo)
			: Test(InTest), What(InWhat), Seconds(InSeconds), So(MoveTemp(InSo)) {}

		virtual bool Update() override
		{
			if (Test->HasAnyErrors() || So())
			{
				return true;
			}
			if (GetCurrentRunTime() > Seconds)
			{
				Test->AddError(FString::Printf(TEXT("no %s after %.0f s"), *What, Seconds));
				return true;
			}
			return false;
		}

	private:
		FAutomationTestBase* Test;
		FString What;
		double Seconds;
		TFunction<bool()> So;
	};

	bool Playing()
	{
		const UFFLinkSubsystem* Game = Link(Player());
		const FfFrame* Frame = Game ? Game->Frame() : nullptr;
		return Frame && Frame->state == FF_PLAYING;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFFYardLoads, "FactoryFighter.Game.YardLoads", Flags)
bool FFFYardLoads::RunTest(const FString&)
{
	ADD_LATENT_AUTOMATION_COMMAND(FUntil(this, TEXT("player in the yard"), Patience, [] { return Player() != nullptr; }));
	ADD_LATENT_AUTOMATION_COMMAND(FUntil(this, TEXT("look at the yard"), Patience, [this]
	{
		const UClass* Yard = FindObject<UClass>(nullptr, TEXT("/Script/FFYard.FFYard"));
		int32 Meshes = 0;
		for (TActorIterator<AActor> It(Player()->GetWorld()); It; ++It)
		{
			if (!Yard || !It->IsA(Yard))
			{
				continue;
			}
			TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
			for (const UStaticMeshComponent* Part : Parts)
			{
				const UInstancedStaticMeshComponent* Many = Cast<UInstancedStaticMeshComponent>(Part);
				Meshes += Many ? Many->GetInstanceCount() : 1;
				if (!Part->GetStaticMesh())
				{
					AddError(FString::Printf(TEXT("%s has no mesh"), *Part->GetName()));
					continue;
				}
				for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
				{
					const UMaterialInterface* Material = Part->GetMaterial(Slot);
					if (!Material || Material->GetMaterial() == UMaterial::GetDefaultMaterial(MD_Surface))
					{
						AddError(FString::Printf(TEXT("%s has no material in slot %d"), *Part->GetStaticMesh()->GetName(), Slot));
					}
				}
			}
		}
		// A handful would mean that most of it was not made.
		TestTrue(FString::Printf(TEXT("a whole yard, not %d pieces"), Meshes), Meshes >= 50);
		return true;
	}));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFFLibraryPlays, "FactoryFighter.Game.LibraryPlays", Flags)
bool FFFLibraryPlays::RunTest(const FString&)
{
	ADD_LATENT_AUTOMATION_COMMAND(FUntil(this, TEXT("running game"), Patience, [this]
	{
		const UFFLinkSubsystem* Game = Link(Player());
		if (Game && !Game->Problem().IsEmpty())
		{
			AddError(Game->Problem());
		}
		return Playing();
	}));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFFWalks, "FactoryFighter.Game.Walks", Flags)
bool FFFWalks::RunTest(const FString&)
{
	// Shared by the steps below: the test itself has returned by then.
	const TSharedRef<FVector> From = MakeShared<FVector>();
	ADD_LATENT_AUTOMATION_COMMAND(FUntil(this, TEXT("running game"), Patience, [From]
	{
		if (!Playing())
		{
			return false;
		}
		*From = FFPlace::Vector(Link(Player())->Frame()->me.feet);
		FFFWish Wish;
		Wish.Forward = 1.0;
		Player()->Hold(Wish);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FUntil(this, TEXT("5 metres walked"), 10.0, [From]
	{
		return FVector::Dist2D(*From, FFPlace::Vector(Link(Player())->Frame()->me.feet)) > 500.0;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FUntil(this, TEXT("eyes that follow the body"), 2.0, []
	{
		const APawn* Body = Player()->GetPawn();
		return Body && FVector::Dist2D(Body->GetActorLocation(), FFPlace::Vector(Link(Player())->Frame()->me.feet)) < 100.0;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([]
	{
		if (AFFPlayerController* Who = Player())
		{
			Who->Hold({});
		}
		return true;
	}));
	return true;
}

#endif
