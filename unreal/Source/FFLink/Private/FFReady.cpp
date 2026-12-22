#include "FFReady.h"

#include "AssetCompilingManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "PipelineStateCache.h"
#include "UObject/UObjectIterator.h"

int32 FFReady::Missing(const UWorld* World)
{
	int32 Left = FAssetCompilingManager::Get().GetNumRemainingAssets() + int32(PipelineStateCache::NumActivePrecacheRequests());
	for (TObjectIterator<UStaticMeshComponent> Part; Part; ++Part)
	{
		if (Part->GetWorld() != World || !Part->GetStaticMesh())
		{
			continue;
		}
		Left += Part->GetStaticMesh()->IsFullyStreamedIn() ? 0 : 1;
		TArray<UTexture*> Used;
		Part->GetUsedTextures(Used, EMaterialQualityLevel::High);
		for (UTexture* One : Used)
		{
			Left += One && One->HasPendingInitOrStreaming() ? 1 : 0;
#if WITH_EDITOR
			// Only the editor makes pictures ready while it runs, and shows a placeholder meanwhile.
			Left += One && One->IsDefaultTexture() ? 1 : 0;
#endif
		}
	}
	return Left;
}
