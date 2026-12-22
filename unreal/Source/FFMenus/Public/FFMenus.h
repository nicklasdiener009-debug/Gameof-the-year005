#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFMenus.generated.h"

class SFFMenus;
struct FFFMenusLibrary;

/// What the display during play shows; the player's side fills it.
struct FFFMenusPlay
{
	/// What the number keys take in hand: kind and id.
	TArray<TPair<FString, FString>> Slots;
	TPair<FString, FString> Held;
	/// One line of help, and whether it says that something can't be done.
	FString Hint;
	bool bHintIsBad = false;
	/// How far taking away has come: 0 to 1.
	float TakingAway = 0.f;
};

DECLARE_MULTICAST_DELEGATE_OneParam(FFFOnMenusOpen, bool);
DECLARE_MULTICAST_DELEGATE_TwoParams(FFFOnMenusHold, const FString&, const FString&);

/// The screens and the display during play. All of it is drawn in crates/menus.
///
///     -FFMenusSample[=folder of the repository]   the made-up game answers, until the real one can
///     -FFMenusShow=build_menu, or machine:106     opens this screen at the start
///
/// Without the first one nothing is shown yet: the library of the game doesn't answer menus so far.
UCLASS()
class FFMENUS_API AFFMenus : public AActor
{
	GENERATED_BODY()

public:
	AFFMenus();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;

	/// Null when this world has none.
	static AFFMenus* Of(const UWorld* World);

	/// "build_menu", or "machine" about an entity.
	bool Show(const FString& Screen, uint64 About = 0);
	void Hide();
	bool IsOpen() const;
	void SetPlay(const FFFMenusPlay& Play);
	/// Why something was refused, by its word in crates/api such as "no_room".
	void Refuse(const FString& Why);

	/// True: give us the mouse and let the body stand still. False: take it back.
	FFFOnMenusOpen OnOpen;
	/// Something to build was chosen: its kind ("machine", "structure", "line", ...) and its id.
	FFFOnMenusHold OnHold;

private:
	TSharedPtr<SFFMenus> Widget;
	/// Only its functions; the widget owns what is behind them.
	TSharedPtr<FFFMenusLibrary> Library;
};
