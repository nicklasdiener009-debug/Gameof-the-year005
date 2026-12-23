#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFBlows.generated.h"

class UFFLinkSubsystem;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
struct FfBlow;
struct FfFights;
struct FfFrame;
struct FfSword;

/// What a fight throws into the air: the streak behind a blade, the glint when somebody's strike can't be called back any
/// more, sparks where steel meets, dust and drops where a body is struck, the burst of a spell.
/// All of it is thin lines of light in one component, drawn with the material of the building tool.
/// It decides nothing: what happened comes from the library.
UCLASS()
class FFCOMBAT_API AFFBlows : public AActor
{
	GENERATED_BODY()

public:
	AFFBlows();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void Tick(float DeltaTime) override;

private:
	/// A short line that flies and fades.
	struct FBit
	{
		FVector At, Way;
		FLinearColor Colour;
		float Left = 0.f, Whole = 1.f;
		/// cm of thickness, and of length for each cm/s.
		float Thick = 0.6f, Long = 0.018f;
		/// How much of its speed it loses in a second, and how much it falls.
		float Slows = 1.5f, Falls = 981.f;
	};
	/// Where the tip and the middle of a blade were.
	struct FPast { FVector Tip, Middle; float Age = 0.f; };
	struct FBlade
	{
		TArray<FPast> Past;
		uint32 Doing = 0;
		bool bStillThere = true;
	};

	void OnFrame(const FfFrame& Frame);
	void Meet(const FfFrame& Frame, const FfBlow& Blow);
	void Burst(const FVector& At, const FVector& Way, const FLinearColor& Colour, int32 Count, float Speed, float Wide);
	void Light(const FVector& At, const FLinearColor& Colour, float Candelas);
	void Follow(const FfFights& Fights, float Time);
	void Line(const FVector& From, const FVector& To, float Thick, const FLinearColor& Colour);

	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Lines;
	UPROPERTY() TObjectPtr<UPointLightComponent> Flash;

	TArray<FBit> Bits;
	TMap<uint32, FBlade> Blades;
	/// What is drawn in this picture, four numbers of colour for each line.
	TArray<FTransform> Places;
	TArray<float> Colours;
	FRandomStream Chance;
	FDelegateHandle Listening;
	bool bOrdered = false;
};
