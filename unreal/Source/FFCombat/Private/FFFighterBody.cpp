#include "FFFighterBody.h"

#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/FileHelper.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "PhysicsEngine/SkeletalBodySetup.h"

using namespace FFFight;

namespace
{
	struct FFighterProxy : public FAnimInstanceProxy
	{
		explicit FFighterProxy(UAnimInstance* Of) : FAnimInstanceProxy(Of) {}

		virtual void PreUpdate(UAnimInstance* Of, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(Of, DeltaSeconds);
			Bones = CastChecked<UFFFighterPose>(Of)->Bones;
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			Output.ResetToRefPose();
			const FBoneContainer& Known = Output.Pose.GetBoneContainer();
			for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
			{
				const int32 Me = Known.MakeMeshPoseIndex(Bone).GetInt();
				const FCompactPoseBoneIndex Above = Known.GetParentBoneIndex(Bone);
				if (Bones.IsValidIndex(Me) && Above.GetInt() != INDEX_NONE)
				{
					Output.Pose[Bone] = Bones[Me].GetRelativeTransform(Bones[Known.MakeMeshPoseIndex(Above).GetInt()]);
				}
				else if (Bones.IsValidIndex(Me))
				{
					Output.Pose[Bone] = Bones[Me];
				}
			}
			return true;
		}

		TArray<FTransform> Bones;
	};

	/// One solid part. From its bone to the next, or a little further along the same way.
	struct FPart { Bone Is, On, To; float More, Radius, Weight, Swing, Twist, Bends; };
	constexpr FPart Parts[] = {
		{Pelvis, Root, Spine1, 0.f, 0.13f, 14.f, 0.f, 0.f, 0.f},
		{Spine2, Pelvis, Spine3, 0.f, 0.14f, 12.f, 22.f, 18.f, 0.f},
		{Spine3, Spine2, Neck, 0.f, 0.14f, 14.f, 18.f, 18.f, 0.f},
		{Head, Spine3, Head, 0.12f, 0.10f, 6.f, 38.f, 40.f, 0.f},
		{ArmL, Spine3, ForeL, 0.f, 0.052f, 3.5f, 80.f, 45.f, 0.f},
		{ForeL, ArmL, HandL, 0.f, 0.044f, 2.f, 6.f, 40.f, 135.f},
		{HandL, ForeL, HandL, 0.09f, 0.04f, 0.8f, 35.f, 10.f, 0.f},
		{ArmR, Spine3, ForeR, 0.f, 0.052f, 3.5f, 80.f, 45.f, 0.f},
		{ForeR, ArmR, HandR, 0.f, 0.044f, 2.f, 6.f, 40.f, 135.f},
		{HandR, ForeR, HandR, 0.09f, 0.04f, 0.8f, 35.f, 10.f, 0.f},
		{ThighL, Pelvis, ShinL, 0.f, 0.075f, 10.f, 55.f, 25.f, 0.f},
		{ShinL, ThighL, FootL, 0.f, 0.055f, 5.f, 3.f, 8.f, 140.f},
		{FootL, ShinL, FootL, 0.14f, 0.045f, 1.5f, 25.f, 12.f, 0.f},
		{ThighR, Pelvis, ShinR, 0.f, 0.075f, 10.f, 55.f, 25.f, 0.f},
		{ShinR, ThighR, FootR, 0.f, 0.055f, 5.f, 3.f, 8.f, 140.f},
		{FootR, ShinR, FootR, 0.14f, 0.045f, 1.5f, 25.f, 12.f, 0.f},
	};
}

FAnimInstanceProxy* UFFFighterPose::CreateAnimInstanceProxy()
{
	return new FFighterProxy(this);
}

bool FFFFighterSuit::Load(const FString& File, const USkeletalMesh& Mesh)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *File) || !Costume.Read(TCHAR_TO_UTF8(*Text)))
	{
		return false;
	}
	const FReferenceSkeleton& Skeleton = Mesh.GetRefSkeleton();
	Rest = Skeleton.GetRefBonePose();
	for (int32 I = 0; I < Rest.Num(); ++I)
	{
		if (const int32 Above = Skeleton.GetParentIndex(I); Above != INDEX_NONE)
		{
			Rest[I] = Rest[I] * Rest[Above];
		}
	}
	for (const Costume::Joint& One : Costume.Joints)
	{
		const int32 Found = Skeleton.FindBoneIndex(FName(UTF8_TO_TCHAR(One.Name.c_str())));
		if (Found == INDEX_NONE)
		{
			return false;
		}
		Bone.Add(Found);
		// However the import turned the bones: only what changes against the rest is handed on.
		Between.Add(Rest[Found] * FFFighterSpace::To(One.Rest).Inverse());
	}
	return true;
}

void FFFFighterSuit::Fill(const std::vector<Place>& Joints, TArray<FTransform>& Out) const
{
	Out = Rest;
	for (int32 I = 0; I < Bone.Num(); ++I)
	{
		Out[Bone[I]] = Between[I] * FFFighterSpace::To(Joints[I]);
	}
}

Place FFFFighterSuit::Joint(int32 Number, const FTransform& Now) const
{
	return FFFighterSpace::From(Between[Number].Inverse() * Now);
}

UPhysicsAsset* FFFFighterSuit::Solid(USkeletalMesh* Mesh, UObject* Owner) const
{
	UPhysicsAsset* Made = NewObject<UPhysicsAsset>(Owner);
	const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
	const FVector Ahead(0.0, 1.0, 0.0);
	const auto Number = [this](FFFight::Bone Is) { return Bone[Costume.Find(BoneNames[Is])]; };
	const auto Way = [&](const FPart& Part) -> FVector
	{
		if (Part.To != Part.Is)
		{
			return Rest[Number(Part.To)].GetLocation() - Rest[Number(Part.Is)].GetLocation();
		}
		// Hands go on from the forearm, feet point ahead, the head goes up.
		const FVector On = Part.Is == HandL || Part.Is == HandR ? Rest[Number(Part.Is)].GetLocation() - Rest[Number(Part.On)].GetLocation()
			: Part.Is == Head ? FVector(0.0, 0.1, 1.0) : FVector(0.0, 1.0, -0.35);
		return On.GetSafeNormal() * Part.More * 100.0;
	};
	for (const FPart& Part : Parts)
	{
		const int32 Me = Number(Part.Is);
		const FVector From = Rest[Me].GetLocation(), Long = Way(Part);
		USkeletalBodySetup* Body = NewObject<USkeletalBodySetup>(Made);
		Body->BoneName = Skeleton.GetBoneName(Me);
		Body->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		Body->PhysicsType = PhysType_Default;
		FKSphylElem Shape(Part.Radius * 100.f, float(Long.Size()));
		Shape.Center = Rest[Me].InverseTransformPosition(From + Long * 0.5);
		Shape.Rotation = Rest[Me].InverseTransformRotation(FQuat::FindBetweenVectors(FVector::UpVector, Long)).Rotator();
		Body->AggGeom.SphylElems.Add(Shape);
		Body->DefaultInstance.SetMassOverride(Part.Weight);
		Body->DefaultInstance.LinearDamping = 0.05f;
		Body->DefaultInstance.AngularDamping = 1.2f;
		Body->CreatePhysicsMeshes();
		Made->SkeletalBodySetups.Add(Body);
	}
	Made->UpdateBodySetupIndexMap();
	for (const FPart& Part : Parts)
	{
		if (Part.On == Root)
		{
			continue;
		}
		const int32 Me = Number(Part.Is), Above = Number(Part.On);
		const FVector Along = Way(Part).GetSafeNormal();
		// An elbow bends forwards, a knee backwards, from straight; everything else swings round where it is at rest.
		const FVector Bend = (Part.Is == ForeL || Part.Is == ForeR ? Ahead : -Ahead);
		const FVector Side = (Bend - Along * (Bend | Along)).GetSafeNormal();
		const double Half = FMath::DegreesToRadians(Part.Bends * 0.5);
		const FMatrix Mine = FRotationMatrix::MakeFromXZ(Along, Along ^ Side);
		const FMatrix Middle = FRotationMatrix::MakeFromXZ(Along * FMath::Cos(Half) + Side * FMath::Sin(Half), Along ^ Side);
		const FVector At = Rest[Me].GetLocation();

		UPhysicsConstraintTemplate* Joint = NewObject<UPhysicsConstraintTemplate>(Made);
		FConstraintInstance& Is = Joint->DefaultInstance;
		Is.JointName = Is.ConstraintBone1 = Skeleton.GetBoneName(Me);
		Is.ConstraintBone2 = Skeleton.GetBoneName(Above);
		Is.SetRefFrame(EConstraintFrame::Frame1, FTransform(Mine.ToQuat(), At).GetRelativeTransform(Rest[Me]));
		Is.SetRefFrame(EConstraintFrame::Frame2, FTransform(Middle.ToQuat(), At).GetRelativeTransform(Rest[Above]));
		Is.SetLinearXLimit(LCM_Locked, 0.f);
		Is.SetLinearYLimit(LCM_Locked, 0.f);
		Is.SetLinearZLimit(LCM_Locked, 0.f);
		Is.SetAngularSwing1Limit(ACM_Limited, Part.Bends > 0.f ? Part.Bends * 0.5f : Part.Swing);
		Is.SetAngularSwing2Limit(ACM_Limited, Part.Swing);
		Is.SetAngularTwistLimit(ACM_Limited, Part.Twist);
		Is.SetDisableCollision(true);
#if WITH_EDITOR
		Joint->SetDefaultProfile(Is);
#endif
		Made->ConstraintSetup.Add(Joint);
	}
	// Parts of the trunk lie inside each other, and thighs and upper arms start in it.
	const auto Trunk = [](FFFight::Bone Is) { return Is == Pelvis || Is == Spine2 || Is == Spine3; };
	for (int32 A = 0; A < UE_ARRAY_COUNT(Parts); ++A)
	{
		for (int32 B = A + 1; B < UE_ARRAY_COUNT(Parts); ++B)
		{
			const bool bRoots = Parts[B].Is == ThighL || Parts[B].Is == ThighR || Parts[B].Is == ArmL || Parts[B].Is == ArmR || Parts[B].Is == Head;
			if (Trunk(Parts[A].Is) && (Trunk(Parts[B].Is) || bRoots))
			{
				Made->DisableCollision(A, B);
			}
		}
	}
	Made->UpdateBoundsBodiesArray();
	return Made;
}
