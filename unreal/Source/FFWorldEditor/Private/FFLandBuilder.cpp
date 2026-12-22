#include "FFLandBuilder.h"

#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFLand, Log, All);

ALandscape* UFFLandBuilder::BuildLandscape(const FString& File, int32 Points, int32 Component, FVector Location, FVector Scale, UMaterialInterface* Material)
{
	constexpr int32 Sections = 2;
	UWorld* World = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	if (!World || !Material || Points < 2 || Component < Sections || Component % Sections || (Points - 1) % Component)
	{
		UE_LOG(LogFFLand, Error, TEXT("No level, no material, or %d points don't fill components of %d."), Points, Component);
		return nullptr;
	}
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *File) || Bytes.Num() != int64(Points) * Points * 2)
	{
		UE_LOG(LogFFLand, Error, TEXT("%s should hold %d by %d heights."), *File, Points, Points);
		return nullptr;
	}
	TArray<uint16> Heights;
	Heights.SetNumUninitialized(Points * Points);
	FMemory::Memcpy(Heights.GetData(), Bytes.GetData(), Bytes.Num());

	ALandscape* Land = World->SpawnActor<ALandscape>(Location, FRotator::ZeroRotator);
	if (!Land)
	{
		UE_LOG(LogFFLand, Error, TEXT("The level takes no landscape."));
		return nullptr;
	}
	Land->SetActorLabel(TEXT("Land"));
	Land->SetActorRelativeScale3D(Scale);
	Land->LandscapeMaterial = Material;

	// The empty key is the finished land, as Unreal's own dialog for a new landscape passes it.
	TMap<FGuid, TArray<uint16>> HeightsByLayer;
	HeightsByLayer.Add(FGuid(), MoveTemp(Heights));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> PaintByLayer;
	PaintByLayer.Add(FGuid(), {});
	Land->Import(FGuid::NewGuid(), 0, 0, Points - 1, Points - 1, Sections, Component / Sections, HeightsByLayer, nullptr, PaintByLayer,
		ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());

	ULandscapeInfo* Info = Land->GetLandscapeInfo();
	if (!Info)
	{
		UE_LOG(LogFFLand, Error, TEXT("Unreal did not accept the heights."));
		World->DestroyActor(Land);
		return nullptr;
	}
	Info->UpdateLayerInfoMap(Land);
	if (FBoolProperty* Nanite = FindFProperty<FBoolProperty>(ALandscapeProxy::StaticClass(), TEXT("bEnableNanite")))
	{
		Nanite->SetPropertyValue_InContainer(Land, true);
	}
	Land->RegisterAllComponents();
	Land->PostEditChange();
	Land->MarkPackageDirty();
	return Land;
}

bool UFFLandBuilder::SetSteps(UStaticMesh* Mesh, const TArray<float>& From)
{
	if (!Mesh || From.Num() != Mesh->GetNumSourceModels())
	{
		UE_LOG(LogFFLand, Error, TEXT("%s has not %d steps."), *GetNameSafe(Mesh), From.Num());
		return false;
	}
	// Unreal counts in the share of the screen's height that the shape fills, here with 46 degrees from top to bottom.
	const float Fills = Mesh->GetBounds().SphereRadius / FMath::Tan(FMath::DegreesToRadians(23.f));
	Mesh->Modify();
	Mesh->SetAutoComputeLODScreenSize(false);
	for (int32 i = 0; i < From.Num(); ++i)
	{
		Mesh->GetSourceModel(i).ScreenSize = FPerPlatformFloat(i ? Fills / From[i] : 2.f);
	}
	Mesh->PostEditChange();
	Mesh->MarkPackageDirty();
	return true;
}
