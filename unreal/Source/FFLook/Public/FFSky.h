#pragma once
#include "CoreMinimal.h"
#include "FFMood.h"
#include "GameFramework/Actor.h"
#include "FFSky.generated.h"

class FJsonObject;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMeshComponent;

struct FfWeather;

/// Sun, moon, sky, air and the colours of the picture, from Data/light.json. In the running game they follow its hour
/// and weather; films and measurements without weather keep one late afternoon.
UCLASS()
class FFLOOK_API AFFSky : public AActor
{
	GENERATED_BODY()

public:
	AFFSky();
	virtual void BeginPlay() override;
	virtual void Tick(float Seconds) override;

private:
	bool Read(const TSharedPtr<FJsonObject>& Light);
	/// Where sun or moon stand, and how much of the sky is covered.
	void Turn(const FfWeather& Weather);
	/// Gives the engine the light of this moment. `Share`: how much of sun or moon is above the horizon.
	void Wear(const FFMood& Mood, float Share);
	/// 1 where a roof is overhead, in between at its edge.
	float Roofed() const;

	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Sky;
	UPROPERTY() TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Clouds;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Paint;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Picture;
	/// The light of films, and that of the running game.
	FFMood Still;
	FFDay Day;
	FFMood Worn;
	bool bReady = false;
	float Dense = 0.f;
	float Seen = 1.f;
	float Rays = 0.f;
	float UnderRoof = 0.f;
	/// Seconds until the next look at hour and roofs.
	float Next = 0.f;
	float Roof = 0.f;
	float RoofHere = 0.f;
	FRotator Turned = FRotator(MAX_flt, 0.f, 0.f);
};
