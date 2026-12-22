#pragma once
#include "Animation/AnimInstance.h"
#include "CoreMinimal.h"
#include "FFCostume.h"
#include "FFFighterBody.generated.h"

class UPhysicsAsset;
class USkeletalMesh;

/// From the space of a body in our models (x left, y up, z forward, metres) to Unreal's import of it.
namespace FFFighterSpace
{
	inline FVector To(const FFFight::Vec& V) { return FVector(V.X, V.Z, V.Y) * 100.0; }
	inline FFFight::Vec From(const FVector& V) { return FFFight::Vec{float(V.X), float(V.Z), float(V.Y)} * 0.01f; }
	inline FQuat To(const FFFight::Rot& R)
	{
		const FFFight::Quat Q = R.ToQuat();
		return FQuat(-Q.X, -Q.Z, -Q.Y, Q.W).GetNormalized();
	}
	inline FFFight::Rot From(const FQuat& Q) { return FFFight::Rot::Of({float(-Q.X), float(-Q.Z), float(-Q.Y), float(Q.W)}); }
	inline FTransform To(const FFFight::Place& P) { return FTransform(To(P.R), To(P.P)); }
	inline FFFight::Place From(const FTransform& T) { return {From(T.GetRotation()), From(T.GetLocation())}; }
}

/// Shows on a skeleton what FFBodyPose and FFCostume worked out: gives Unreal every bone as it is.
UCLASS(Transient, NotBlueprintable)
class UFFFighterPose : public UAnimInstance
{
	GENERATED_BODY()

public:
	/// In the space of the component, in the order of the mesh. Empty: at rest.
	TArray<FTransform> Bones;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

/// What belongs to one suit of armour and never changes.
struct FFFFighterSuit
{
	FFFight::Costume Costume;
	/// For each joint of the costume its bone in the mesh, and what is between the two turns at rest.
	TArray<int32> Bone;
	TArray<FTransform> Between;
	/// Every bone of the mesh at rest, in the space of the component.
	TArray<FTransform> Rest;

	bool Load(const FString& File, const USkeletalMesh& Mesh);
	/// The whole skeleton for UFFFighterPose.
	void Fill(const std::vector<FFFight::Place>& Joints, TArray<FTransform>& Out) const;
	/// Back from Unreal, for a body that has fallen.
	FFFight::Place Joint(int32 Number, const FTransform& Bone) const;
	/// Solid parts of a body and how far each joint goes, made here and not in the editor.
	UPhysicsAsset* Solid(USkeletalMesh* Mesh, UObject* Owner) const;
};
