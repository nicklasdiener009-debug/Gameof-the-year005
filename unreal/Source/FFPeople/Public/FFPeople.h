#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFPeople.generated.h"

class UCameraComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UPointLightComponent;
class UFFLinkSubsystem;
struct FfBody;
struct FfFrame;

/// Everybody who isn't fighting, and the own player's arms. Make/people.py makes what it draws with.
/// It decides nothing: where people are and what they do comes from the library.
UCLASS()
class FFPEOPLE_API AFFPeople : public AActor
{
	GENERATED_BODY()

public:
	AFFPeople();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void Tick(float DeltaTime) override;

	/// Null while there is none.
	static AFFPeople* Of(const UWorld* World);

	/// Somebody else draws this player from now on, such as the one who draws fighters, or no longer.
	void Hide(uint32 Player, bool bByOthers);

	/// Whether there is a pack to draw bodies with.
	bool Draws() const { return !Meshes.IsEmpty(); }

private:
	struct FInside;
	struct FPerson;

	bool Load();
	void OnFrame(const FfFrame& Frame);
	USkeletalMeshComponent* NewBody(USkeletalMesh* Mesh);
	/// Something that is worn over a body and moves with it. Hidden.
	USkeletalMeshComponent* NewWorn(USkeletalMeshComponent* Body);
	UStaticMeshComponent* NewTool();
	/// What is drawn for an item in somebody's hand, or null.
	UStaticMesh* InHand(const UFFLinkSubsystem& Link, int32 Item);
	void Learn(const UFFLinkSubsystem& Link);
	void Remember(const FfFrame& Frame);
	/// Weapons stick for a moment in what they meet, and who is struck jerks away.
	void FeelBlows(const FfFrame& Frame);
	int32 TakeBody();
	void Leave(FPerson& One);
	/// The mesh of a weapon as the fight rules count them, or null for fists.
	UStaticMesh* Weapon(uint32 Which) const;
	/// The team's cloth, and the armour that somebody who fights wears.
	void Dress(FPerson& One, const FfBody& Is, const uint32 (*Wears)[3], bool bNear);
	/// The body with its cap or without it, and the colours of skin and clothes.
	void Undress(FPerson& One, uint32 Look, bool bHeadwear, bool bSoft = false);
	/// A piece of `Folk`, or none, in a dye.
	void Wear(USkeletalMeshComponent* Piece, int32 Which, uint32 Dye);
	/// Hat, cape, skirt and so on, in their dyes.
	void DressVillager(FPerson& One, const FfBody& Is);
	/// Skin and clothes as somebody chose them, `FfBody.look`.
	void Tone(USkeletalMeshComponent* Body, uint32 Look);
	void Draw(const UFFLinkSubsystem& Link, const FfFrame& Frame, float Time);
	void AddVillagers(const UFFLinkSubsystem& Link, const FfFrame& Frame, const FVector& From, TArray<FfBody>& To) const;
	void DrawArms(const UFFLinkSubsystem& Link, const FfFrame& Frame, float Time);

	/// Near, farther, far.
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Meshes;
	UPROPERTY() TObjectPtr<UStaticMesh> Hammer;
	/// Longsword, axe, mace, dagger.
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Weapons;
	/// The team's cloth: the kerchief of work clothes, and on the left hip over armour.
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Sashes;
	UPROPERTY() TObjectPtr<USkeletalMesh> Kerchief;
	UPROPERTY() TObjectPtr<USkeletalMesh> HipCloth;
	/// The bodies without their cap, for those who wear something on the head; or null.
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Bares;
	/// The near body of villagers with the other face; or null.
	UPROPERTY() TObjectPtr<USkeletalMesh> Soft;
	/// What villagers wear, in the order of `FFVillage::Folk`; null when the pack has none.
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Folk;
	/// The clockwork guard of a ruin, one body at every distance; or null.
	UPROPERTY() TObjectPtr<USkeletalMesh> Guard;
	/// Padded, riveted and plate, each for head, body and limbs; and what each body has on, three a body.
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Armour;
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Worn;
	/// The beard of each body, hidden for most.
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Beards;
	/// By item, as far as somebody held it. Null when the pack has none.
	UPROPERTY() TMap<int32, TObjectPtr<UStaticMesh>> Held;
	/// Bodies with what they hold in the right hand; those that nobody uses are hidden.
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Tools;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Arms;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ArmsTool;
	/// The gleam of a stolen key part: whoever carries one is seen from afar, also in the dark.
	UPROPERTY() TObjectPtr<UPointLightComponent> Gleam;
	TWeakObjectPtr<UCameraComponent> Eyes;
	TSharedPtr<FInside> In;
	TSet<uint32> Hidden;
	FDelegateHandle Listening;
	bool bOrdered = false;
};
