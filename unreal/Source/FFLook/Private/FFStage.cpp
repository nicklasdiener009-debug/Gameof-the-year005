#include "FFStage.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FFReady.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFStage, Log, All);

namespace
{
	/// Light bounces, and settles over many pictures.
	constexpr int32 Settle = 90;
	/// After the picture has been asked for, before the camera moves on.
	constexpr int32 Linger = 5;
	/// Seconds that Unreal may take to prepare shaders and models.
	constexpr double Patience = 900.0;

	/// From x east, y up, z south in metres.
	FVector Place(const TArray<TSharedPtr<FJsonValue>>& V)
	{
		return FVector(-V[2]->AsNumber(), V[0]->AsNumber(), V[1]->AsNumber()) * 100.0;
	}

	/// What the pictures were really drawn with.
	FString Drawing()
	{
		FString Said;
		for (const TCHAR* Name : {TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("r.Lumen.FinalGatherMethod"),
				TEXT("r.ReflectionMethod"), TEXT("r.Lumen.Reflections.Allow"), TEXT("r.Shadow.Virtual.Enable"), TEXT("r.ScreenPercentage"),
				TEXT("r.TextureStreaming")})
		{
			const IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(Name);
			Said += FString::Printf(TEXT("%s %s\n"), Name, Found ? *Found->GetString() : TEXT("unknown"));
		}
		return Said;
	}
}

AFFStage::AFFStage()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFFStage::BeginPlay()
{
	Super::BeginPlay();
	if (!FParse::Value(FCommandLine::Get(), TEXT("FFStage="), Folder))
	{
		SetActorTickEnabled(false);
		return;
	}
	Started = FPlatformTime::Seconds();
	Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	if (!Build() || Views.IsEmpty())
	{
		UE_LOG(LogFFStage, Error, TEXT("Nothing to look at in Data/Made/stage"));
		Leave();
		return;
	}
	FString Plan;
	if (FParse::Value(FCommandLine::Get(), TEXT("FFCosts="), Plan))
	{
		// Only the models: FFCosts looks at them itself.
		SetActorTickEnabled(false);
		return;
	}
	Face(Views[0]);
}

bool AFFStage::Build()
{
	FString Text;
	TSharedPtr<FJsonObject> Plan;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("Data/Made/stage/stage.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan)
	{
		return false;
	}
	const auto Add = [this](USceneComponent* Part)
	{
		Part->SetupAttachment(RootComponent);
		Part->RegisterComponent();
		AddInstanceComponent(Part);
	};
	const auto Mesh = [this](const FString& Path) -> UStaticMeshComponent*
	{
		UStaticMesh* Found = LoadObject<UStaticMesh>(nullptr, *Path);
		if (!Found)
		{
			UE_LOG(LogFFStage, Error, TEXT("%s is missing"), *Path);
			return nullptr;
		}
		UStaticMeshComponent* One = NewObject<UStaticMeshComponent>(this);
		One->SetStaticMesh(Found);
		One->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return One;
	};
	const auto Lamp = [this, &Add](const FVector& At, const FLinearColor& Colour, double Candela, double Reach)
	{
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		Light->SetRelativeLocation(At);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(Candela);
		Light->SetLightColor(Colour);
		Light->SetAttenuationRadius(Reach * 100.0);
		Light->SetSourceRadius(6.f);
		Add(Light);
	};

	const auto Shine = [&Lamp](const FVector& At, const TSharedPtr<FJsonObject>& One)
	{
		const TArray<TSharedPtr<FJsonValue>>& C = One->GetArrayField(TEXT("colour"));
		Lamp(At, FLinearColor(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber()),
			One->GetNumberField(TEXT("candela")), One->GetNumberField(TEXT("reach")));
	};

	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("things")))
	{
		const TSharedPtr<FJsonObject> Thing = Value->AsObject();
		const FString Name = Thing->GetStringField(TEXT("name"));
		if (UStaticMeshComponent* One = Mesh(FString::Printf(TEXT("/Game/Made/Look/%s.%s"), *Name, *Name)))
		{
			One->SetRelativeLocation(Place(Thing->GetArrayField(TEXT("at"))));
			One->SetRelativeRotation(FRotator(0.0, Thing->GetNumberField(TEXT("turn")), 0.0));
			Add(One);
		}
	}
	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("effects")))
	{
		const TSharedPtr<FJsonObject> Effect = Value->AsObject();
		const FString Kind = Effect->GetStringField(TEXT("kind"));
		const FVector At = Place(Effect->GetArrayField(TEXT("at")));
		if (Kind != TEXT("smoke"))
		{
			// Make/stage.py says how strongly; a flame shines from its middle.
			Shine(At + FVector(0.0, 0.0, Kind == TEXT("fire") ? 25.0 : 0.0), Effect);
		}
		if (Kind != TEXT("light"))
		{
			const FString Name = TEXT("fx_") + Kind;
			if (UStaticMeshComponent* One = Mesh(FString::Printf(TEXT("/Game/Made/Yard/%s.%s"), *Name, *Name)))
			{
				One->SetCastShadow(false);
				One->SetRelativeLocation(At);
				One->SetCustomPrimitiveDataFloat(0, 1.f);
				Add(One);
			}
		}
	}
	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("lamps")))
	{
		const TSharedPtr<FJsonObject> One = Value->AsObject();
		Shine(Place(One->GetArrayField(TEXT("at"))), One);
	}
	for (const TSharedPtr<FJsonValue>& Value : Plan->GetArrayField(TEXT("views")))
	{
		const TSharedPtr<FJsonObject> One = Value->AsObject();
		double Wide = 60.0;
		One->TryGetNumberField(TEXT("wide"), Wide);
		Views.Add({One->GetStringField(TEXT("name")), Place(One->GetArrayField(TEXT("eye"))), Place(One->GetArrayField(TEXT("on"))), Wide});
	}
	return true;
}

void AFFStage::Face(const FView& View)
{
	Camera->SetActorLocationAndRotation(View.Eye, (View.On - View.Eye).Rotation());
	Camera->GetCameraComponent()->SetFieldOfView(View.Wide);
}

void AFFStage::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Views.IsValidIndex(Now))
	{
		return;
	}
	if (APlayerController* Eyes = GetWorld()->GetFirstPlayerController(); Eyes && Eyes->GetViewTarget() != Camera)
	{
		Eyes->SetViewTarget(Camera);
	}
	const double Time = FPlatformTime::Seconds();
	const int32 Left = FFReady::Missing(GetWorld());
	if (Left > 0 && Drawn < Settle && Time - Started < Patience)
	{
		// New views need new shaders: begin again when they are there.
		Drawn = -1;
		return;
	}
	if (++Drawn == Settle / 2)
	{
		Since = Time;
	}
	if (Drawn == Settle)
	{
		Times += FString::Printf(TEXT("%s %.1f ms\n"), *Views[Now].Name, (Time - Since) * 1000.0 / (Settle - Settle / 2));
		const FString File = Folder / Views[Now].Name + TEXT(".png");
		FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(File), false, false);
	}
	if (Drawn >= Settle + Linger)
	{
		Drawn = -1;
		if (++Now < Views.Num())
		{
			Face(Views[Now]);
		}
		else
		{
			Leave();
		}
	}
}

void AFFStage::Leave()
{
	SetActorTickEnabled(false);
	// The last file: whoever waits knows that all pictures are there.
	FFileHelper::SaveStringToFile(FString::Printf(TEXT("%sleft %d\nseconds %.1f\n%s"), *Times, FFReady::Missing(GetWorld()), FPlatformTime::Seconds() - Started, *Drawing()),
		*(Folder / TEXT("times.txt")));
	UKismetSystemLibrary::QuitGame(this, GetWorld()->GetFirstPlayerController(), EQuitPreference::Quit, false);
}
