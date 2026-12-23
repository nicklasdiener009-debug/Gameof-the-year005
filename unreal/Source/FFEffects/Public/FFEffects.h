#pragma once

#include "GameFramework/Actor.h"
#include "FFEffects.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialParameterCollection;
class USkyAtmosphereComponent;
class USkyLightComponent;
struct FfWeather;
class UStaticMeshComponent;
class UTexture2D;

/**
 * Rain and falling leaves around the eye, and the numbers that every effect needs: wind, and the light of sun and sky.
 * It also moves the sun and the moon, and thickens or thins the air, as the weather says.
 * All of it comes from the running game's weather, so every player sees the same. The meshes and materials are made by
 * Make/effects.py; without them there is no rain and no leaves, and the day goes by all the same.
 */
UCLASS()
class FFEFFECTS_API AFFEffects : public AActor
{
	GENERATED_BODY()

public:
	AFFEffects();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	UStaticMeshComponent* Falling(const TCHAR* Name);
	void LookForLight();
	/** Turns the sun, the sky's light and the fog from what Data/light.json set to the hour and the weather. */
	void Turn(const FfWeather& Weather);
	/** Hands over how high land and roofs are around the eye. */
	void LookForRoofs(const FVector& Eye);
	void Tell(const TCHAR* Name, float Value);
	void Tell(const TCHAR* Name, const FVector& Value);

	UPROPERTY()
	TObjectPtr<UMaterialParameterCollection> Air;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Rain;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Leaves;

	UPROPERTY()
	TObjectPtr<UTexture2D> Heights;

	TWeakObjectPtr<UDirectionalLightComponent> Sun;
	TWeakObjectPtr<USkyAtmosphereComponent> Sky;
	TWeakObjectPtr<USkyLightComponent> SkyLight;
	TWeakObjectPtr<UExponentialHeightFogComponent> Fog;

	/** The light as it was found, from which every hour is worked out. */
	FLinearColor SunColour = FLinearColor::White;
	FLinearColor FogColour = FLinearColor::White;
	FRotator Turned = FRotator(MAX_flt, 0.f, 0.f);
	float SunLux = 0.f;
	float SkyShare = 0.f;
	float FogDense = 0.f;

	double NextLight = 0.0;
	double NextRoofs = 0.0;
	/** The share of forest around the eye, as shown: it changes slowly. */
	float Trees = 0.f;
	float TreesHere = 0.f;
};
