#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFPeople.generated.h"

class UCameraComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UFFLinkSubsystem;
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
	UStaticMeshComponent* NewTool();
	/// What is drawn for an item in somebody's hand, or null.
	UStaticMesh* InHand(const UFFLinkSubsystem& Link, int32 Item);
	void Learn(const UFFLinkSubsystem& Link);
	void Remember(const FfFrame& Frame);
	int32 TakeBody();
	void Leave(FPerson& One);
	void Draw(const UFFLinkSubsystem& Link, const FfFrame& Frame, float Time);
	void DrawArms(const UFFLinkSubsystem& Link, const FfFrame& Frame, float Time);

	/// Near, farther, far.
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Meshes;
	UPROPERTY() TObjectPtr<UStaticMesh> Hammer;
	/// By item, as far as somebody held it. Null when the pack has none.
	UPROPERTY() TMap<int32, TObjectPtr<UStaticMesh>> Held;
	/// Bodies with what they hold in the right hand; those that nobody uses are hidden.
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Tools;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Arms;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ArmsTool;
	TWeakObjectPtr<UCameraComponent> Eyes;
	TSharedPtr<FInside> In;
	TSet<uint32> Hidden;
	FDelegateHandle Listening;
	bool bOrdered = false;
};
