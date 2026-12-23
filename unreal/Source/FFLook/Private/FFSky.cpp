#include "FFSky.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	// Radius of the sky in centimetres: 100 km, the land is 8 km wide.
	constexpr double SkyFar = 1.0e7;

	FLinearColor Colour(const TSharedPtr<FJsonObject>& From)
	{
		const TArray<TSharedPtr<FJsonValue>>& C = From->GetArrayField(TEXT("colour"));
		return FLinearColor(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber());
	}
}

AFFSky::AFFSky()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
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
	// A ball around the whole land, seen from inside. Its material is made by Make/sky.py.
	Clouds = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Clouds"));
	Clouds->SetupAttachment(Sun);
	Clouds->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Clouds->SetCastShadow(false);
	Clouds->bAffectDynamicIndirectLighting = false;
	Clouds->bAffectDistanceFieldLighting = false;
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

	// -FFClouds=0 leaves the clouds out, to measure them.
	int32 Wanted = K->GetBoolField(TEXT("clouds")) ? 1 : 0;
	FParse::Value(FCommandLine::Get(), TEXT("FFClouds="), Wanted);
	if (Wanted)
	{
		UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		UMaterialInterface* Look = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Made/Sky/M_Sky.M_Sky"));
		if (Ball && Look)
		{
			Clouds->SetStaticMesh(Ball);
			// The ball is a metre wide.
			Clouds->SetWorldScale3D(FVector(2.0 * SkyFar / 100.0));
			Paint = Clouds->CreateDynamicMaterialInstance(0, Look);
			for (const TCHAR* Name : {TEXT("Cover"), TEXT("High"), TEXT("Wind")})
			{
				double Value = 0.0;
				if (K->TryGetNumberField(FString(Name).ToLower(), Value))
				{
					Paint->SetScalarParameterValue(Name, Value);
				}
			}
			Clouds->SetVisibility(true);
			SetActorTickEnabled(true);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("No clouds: Make/sky.py has not run."));
		}
	}

	const TSharedPtr<FJsonObject> F = Light->GetObjectField(TEXT("fog"));
	Fog->SetFogDensity(F->GetNumberField(TEXT("density")));
	Fog->SetFogHeightFalloff(F->GetNumberField(TEXT("falloff")));
	Fog->SetFogInscatteringColor(Colour(F));
	Fog->SetStartDistance(F->GetNumberField(TEXT("start")) * 100.0);
	Fog->SetFogMaxOpacity(F->GetNumberField(TEXT("most")));
	// The sky has its own haze.
	Fog->SetFogCutoffDistance(SkyFar / 2.0);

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

void AFFSky::Tick(float Seconds)
{
	Super::Tick(Seconds);
	// FFEffects turns the sun with the hour, and at night it is the moon: the clouds follow what arrives.
	const FLinearColor Now = Sun->GetLightColor() * Sun->Intensity * Sky->GetAtmosphereTransmitanceOnGroundAtPlanetTop(Sun);
	if (!Now.Equals(Shines, 0.01f))
	{
		Shines = Now;
		Paint->SetVectorParameterValue(TEXT("SunLux"), Now);
	}
}
