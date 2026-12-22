#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFSky.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UVolumetricCloudComponent;

/// Sun, sky, air and picture, from Data/light.json. A simple first version.
UCLASS()
class FFLOOK_API AFFSky : public AActor
{
	GENERATED_BODY()

public:
	AFFSky();
	virtual void BeginPlay() override;

private:
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Sky;
	UPROPERTY() TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Picture;
};
