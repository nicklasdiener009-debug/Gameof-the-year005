#include "FFSky.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Dom/JsonObject.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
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
	Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"));
	Clouds->SetupAttachment(Sun);
	Clouds->SetVisibility(false);
	Picture = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Picture"));
	Picture->SetupAttachment(Sun);
	Picture->bUnbound = true;
}

void AFFSky::BeginPlay()
{
	Super::BeginPlay();
	// -FFLight=file tries other light without touching the game's own.
	FString File = FPaths::ProjectDir() / TEXT("Data/light.json");
	FParse::Value(FCommandLine::Get(), TEXT("FFLight="), File);
	FString Text;
	TSharedPtr<FJsonObject> Light;
	if (!FFileHelper::LoadFileToString(Text, *File)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Light) || !Light)
	{
		UE_LOG(LogTemp, Error, TEXT("%s can't be read."), *File);
		return;
	}
	const TSharedPtr<FJsonObject> S = Light->GetObjectField(TEXT("sun"));
	// Light shines away from where the sun stands.
	SetActorRotation(FRotator(-S->GetNumberField(TEXT("height")), S->GetNumberField(TEXT("from")) + 180.0, 0.0));
	// The air takes its part of the light, most of the blue. What light.json says is what arrives on things.
	const FLinearColor Air = Sky->GetAtmosphereTransmitanceOnGroundAtPlanetTop(Sun);
	FLinearColor Sent = Colour(S);
	for (int32 i = 0; i < 3; ++i)
	{
		Sent.Component(i) /= FMath::Max(Air.Component(i), 0.05f);
	}
	const float Most = FMath::Max3(Sent.R, Sent.G, Sent.B);
	Sun->SetLightColor(Sent / Most);
	Sun->SetIntensity(S->GetNumberField(TEXT("lux")) * Most);
	UE_LOG(LogTemp, Display, TEXT("The air lets through %s of the sun"), *Air.ToString());
	Sun->SetLightSourceAngle(S->GetNumberField(TEXT("wide")));
	const TSharedPtr<FJsonObject> K = Light->GetObjectField(TEXT("sky"));
	SkyLight->SetIntensity(K->GetNumberField(TEXT("light")));
	SkyLight->SetLightColor(Colour(K));
	// Light that comes back from the land, also where the land isn't drawn.
	const TArray<TSharedPtr<FJsonValue>>& B = K->GetArrayField(TEXT("below"));
	SkyLight->bLowerHemisphereIsBlack = true;
	SkyLight->SetLowerHemisphereColor(FLinearColor(B[0]->AsNumber(), B[1]->AsNumber(), B[2]->AsNumber()));
	const float Seen = K->GetNumberField(TEXT("seen"));
	Sky->SetSkyLuminanceFactor(FLinearColor(Seen, Seen, Seen));

	if (K->GetBoolField(TEXT("clouds")))
	{
		// Unreal's own simple clouds, for now.
		if (UMaterialInterface* Puffs = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst")))
		{
			Clouds->SetMaterial(Puffs);
			Clouds->SetVisibility(true);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("No clouds: Unreal's own are not there."));
		}
	}

	const TSharedPtr<FJsonObject> F = Light->GetObjectField(TEXT("fog"));
	Fog->SetFogDensity(F->GetNumberField(TEXT("density")));
	Fog->SetFogHeightFalloff(F->GetNumberField(TEXT("falloff")));
	Fog->SetFogInscatteringColor(Colour(F));
	Fog->SetStartDistance(F->GetNumberField(TEXT("start")) * 100.0);
	Fog->SetFogMaxOpacity(F->GetNumberField(TEXT("most")));

	FPostProcessSettings& P = Picture->Settings;
	P.bOverride_AutoExposureMethod = true;
	P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true;
	P.AutoExposureBias = Light->GetNumberField(TEXT("exposure"));
	const float Contrast = Light->GetNumberField(TEXT("contrast"));
	P.bOverride_ColorContrast = true;
	P.ColorContrast = FVector4(1.0, 1.0, 1.0, Contrast);
	P.bOverride_BloomIntensity = true;
	P.BloomIntensity = Light->GetNumberField(TEXT("bloom"));
	P.bOverride_VignetteIntensity = true;
	P.VignetteIntensity = Light->GetNumberField(TEXT("vignette"));
}
