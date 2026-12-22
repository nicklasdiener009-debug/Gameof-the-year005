#include "FFSky.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	FLinearColor Colour(const TSharedPtr<FJsonObject>& From)
	{
		const TArray<TSharedPtr<FJsonValue>>& C = From->GetArrayField(TEXT("colour"));
		return FLinearColor(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber());
	}
}

AFFSky::AFFSky()
{
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	RootComponent = Sun;
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->bAtmosphereSunLight = true;
	Sky = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Sky"));
	Sky->SetupAttachment(Sun);
	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(Sun);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->bRealTimeCapture = true;
	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Fog->SetupAttachment(Sun);
	Picture = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Picture"));
	Picture->SetupAttachment(Sun);
	Picture->bUnbound = true;
}

void AFFSky::BeginPlay()
{
	Super::BeginPlay();
	FString Text;
	TSharedPtr<FJsonObject> Light;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("Data/light.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Light) || !Light)
	{
		UE_LOG(LogTemp, Error, TEXT("Data/light.json can't be read."));
		return;
	}
	const TSharedPtr<FJsonObject> S = Light->GetObjectField(TEXT("sun"));
	// Light shines away from where the sun stands.
	SetActorRotation(FRotator(-S->GetNumberField(TEXT("height")), S->GetNumberField(TEXT("from")) + 180.0, 0.0));
	Sun->SetLightColor(Colour(S));
	Sun->SetIntensity(S->GetNumberField(TEXT("lux")));
	SkyLight->SetIntensity(Light->GetNumberField(TEXT("sky_light")));

	const TSharedPtr<FJsonObject> F = Light->GetObjectField(TEXT("fog"));
	Fog->SetFogDensity(F->GetNumberField(TEXT("density")));
	Fog->SetFogHeightFalloff(F->GetNumberField(TEXT("falloff")));
	Fog->SetFogInscatteringColor(Colour(F));

	FPostProcessSettings& P = Picture->Settings;
	P.bOverride_AutoExposureMethod = true;
	P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true;
	P.AutoExposureBias = Light->GetNumberField(TEXT("exposure"));
	P.bOverride_BloomIntensity = true;
	P.BloomIntensity = Light->GetNumberField(TEXT("bloom"));
	P.bOverride_VignetteIntensity = true;
	P.VignetteIntensity = Light->GetNumberField(TEXT("vignette"));
}
