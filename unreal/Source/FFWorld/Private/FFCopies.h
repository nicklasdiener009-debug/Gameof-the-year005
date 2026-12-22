#pragma once
#include "CoreMinimal.h"

class AActor;
class UInstancedStaticMeshComponent;
class UStaticMesh;

/// Many copies of one shape in one go.
struct FFFCopies
{
	/// Copies are grouped by squares of this many cm, so that whole groups out of sight cost nothing.
	static constexpr double Square = 102400.0;

	TArray<FTransform> Places;
	/// As many as places, or none.
	TArray<FVector3f> Tints;
	/// In cm; 0 is as far as it is seen.
	float Reach = 0.f;
	bool Shadow = true;

	UInstancedStaticMeshComponent* PutUp(AActor* Owner, UStaticMesh* Shape) const;
};
