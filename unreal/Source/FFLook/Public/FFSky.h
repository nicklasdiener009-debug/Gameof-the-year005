#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FFSky.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMeshComponent;

/// Sun, sky, air and picture, from Data/light.json. A simple first version.
UCLASS()
class FFLOOK_API AFFSky : public AActor
{
	GENERATED_BODY()

public:
	AFFSky();
	virtual void BeginPlay() override;
	virtual void Tick(float Seconds) override;

private:
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Sky;
	UPROPERTY() TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Clouds;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Paint;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Picture;
	/// The light that the clouds were given last.
	FLinearColor Shines = FLinearColor(-1.f, -1.f, -1.f);
};
