#include "FFCopies.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"

/// Further off, in cm, nobody sees the wind.
static constexpr int32 Windless = 9000;

UInstancedStaticMeshComponent* FFFCopies::PutUp(AActor* Owner, UStaticMesh* Shape) const
{
	// Shapes with lighter versions need the kind of copies that picks one for each group by distance.
	UHierarchicalInstancedStaticMeshComponent* Grouped =
		Shape->GetNumLODs() > 1 && !Shape->HasValidNaniteData() ? NewObject<UHierarchicalInstancedStaticMeshComponent>(Owner) : nullptr;
	UInstancedStaticMeshComponent* Copies = Grouped ? Grouped : NewObject<UInstancedStaticMeshComponent>(Owner);
	if (Grouped)
	{
		Grouped->bAutoRebuildTreeOnInstanceChanges = false;
	}
	Copies->SetMobility(EComponentMobility::Static);
	Copies->SetStaticMesh(Shape);
	Copies->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Copies->SetCanEverAffectNavigation(false);
	Copies->SetCastShadow(Shadow);
	Copies->SetWorldPositionOffsetDisableDistance(Windless);
	Copies->SetNumCustomDataFloats(3);
	if (Reach > 0.f)
	{
		Copies->SetCullDistances(FMath::RoundToInt32(Reach * 0.7f), FMath::RoundToInt32(Reach));
	}
	Copies->SetupAttachment(Owner->GetRootComponent());
	Copies->AddInstances(Places, false, true);
	for (int32 i = 0; i < Places.Num(); ++i)
	{
		const FVector3f Tint = Tints.IsValidIndex(i) ? Tints[i] : FVector3f::OneVector;
		const float Numbers[] = {Tint.X, Tint.Y, Tint.Z};
		Copies->SetCustomData(i, Numbers, false);
	}
	if (Grouped)
	{
		Grouped->BuildTreeIfOutdated(false, true);
	}
	// Registered last: everything reaches the graphics card in one go.
	Copies->RegisterComponent();
	Owner->AddInstanceComponent(Copies);
	return Copies;
}
