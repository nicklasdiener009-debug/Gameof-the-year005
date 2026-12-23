#include "FFCosts.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FFReady.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "RenderTimer.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogFFCosts, Log, All);

namespace
{
/** Seconds that Unreal may take to prepare shaders after a change. */
constexpr double Patience = 600.0;
/** Pictures after a screenshot was asked for, before anything changes again. */
constexpr int32 Linger = 5, LingerParts = 20;

FVector Place(const TArray<TSharedPtr<FJsonValue>>& V)
{
	return FVector(V[0]->AsNumber(), V[1]->AsNumber(), V[2]->AsNumber());
}

IConsoleVariable* Setting(const FString& Name)
{
	IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(*Name);
	if (!Found)
	{
		UE_LOG(LogFFCosts, Warning, TEXT("There is no setting %s"), *Name);
	}
	return Found;
}

float Middle(const TArray<TStaticArray<float, 7>>& Times, int32 Part)
{
	TArray<float> Sorted;
	for (const TStaticArray<float, 7>& T : Times)
	{
		Sorted.Add(T[Part]);
	}
	Sorted.Sort();
	return Sorted.IsEmpty() ? 0.f : Sorted[Sorted.Num() / 2];
}
}

AFFCosts::AFFCosts()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFFCosts::BeginPlay()
{
	Super::BeginPlay();
	FString Plan;
	if (!FParse::Value(FCommandLine::Get(), TEXT("FFCosts="), Plan))
	{
		return;
	}
	FParse::Value(FCommandLine::Get(), TEXT("FFCostsOut="), Folder);
	Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	SetActorTickEnabled(true);
	if (!Read(Plan) || Views.IsEmpty() || Trials.IsEmpty())
	{
		UE_LOG(LogFFCosts, Error, TEXT("%s can't be read"), *Plan);
		Leave();
		return;
	}
	FFileHelper::SaveStringToFile(TEXT("view,trial,frame_ms,game_ms,render_ms,rhi_ms,gpu_ms,calls,triangles,memory_mb,left\n"), *(Folder / TEXT("costs.csv")));
	Begin();
}

bool AFFCosts::Read(const FString& Plan)
{
	FString Text;
	TSharedPtr<FJsonObject> All;
	if (!FFileHelper::LoadFileToString(Text, *Plan) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), All) || !All)
	{
		return false;
	}
	Settle = All->GetIntegerField(TEXT("settle"));
	Measure = All->GetIntegerField(TEXT("measure"));
	All->TryGetNumberField(TEXT("step"), Step);
	for (const TSharedPtr<FJsonValue>& Value : All->GetArrayField(TEXT("views")))
	{
		const TSharedPtr<FJsonObject> One = Value->AsObject();
		Views.Add({One->GetStringField(TEXT("name")), Place(One->GetArrayField(TEXT("eye"))), Place(One->GetArrayField(TEXT("on"))),
			One->GetNumberField(TEXT("wide")), One->HasTypedField<EJson::Boolean>(TEXT("player"))});
	}
	for (const TSharedPtr<FJsonValue>& Value : All->GetArrayField(TEXT("trials")))
	{
		const TSharedPtr<FJsonObject> One = Value->AsObject();
		FTrial& Added = Trials.Add_GetRef({One->GetStringField(TEXT("name")), {}, {}, 0, One->GetBoolField(TEXT("picture")), One->GetBoolField(TEXT("parts"))});
		for (const auto& [Name, To] : One->GetObjectField(TEXT("set"))->Values)
		{
			Added.Set.Emplace(FString(Name), To->AsString());
		}
		One->TryGetStringArrayField(TEXT("hide"), Added.Hide);
		One->TryGetNumberField(TEXT("beyond"), Added.Beyond);
	}
	return true;
}

void AFFCosts::Begin()
{
	const FView& V = Views[View];
	Camera->SetActorLocationAndRotation(V.Eye, (V.On - V.Eye).Rotation());
	Camera->GetCameraComponent()->SetFieldOfView(V.Wide);
	for (const TPair<FString, FString>& One : Trials[Trial].Set)
	{
		if (IConsoleVariable* Found = Setting(One.Key))
		{
			Before.Emplace(One.Key, Found->GetString());
			Found->Set(*One.Value, ECVF_SetByConsole);
		}
	}
	const FTrial& T = Trials[Trial];
	for (TObjectIterator<UInstancedStaticMeshComponent> Copies; Copies && !T.Hide.IsEmpty(); ++Copies)
	{
		if (Copies->GetWorld() != GetWorld() || !Copies->GetStaticMesh())
		{
			continue;
		}
		const FString Name = Copies->GetStaticMesh()->GetName();
		if (T.Hide.ContainsByPredicate([&Name](const FString& Start) { return Name.StartsWith(Start); }))
		{
			Hidden.Add({*Copies, Copies->InstanceStartCullDistance, Copies->InstanceEndCullDistance});
			// 0 would mean without an end.
			Copies->SetCullDistances(FMath::Max(1, T.Beyond), FMath::Max(1, T.Beyond));
		}
	}
	if (!T.Hide.IsEmpty())
	{
		UE_LOG(LogFFCosts, Display, TEXT("%s: %d groups of copies left out"), *T.Name, Hidden.Num());
	}
	Times.Reset();
	Drawn = 0;
	WaitingSince = FPlatformTime::Seconds();
}

void AFFCosts::End()
{
	for (int32 i = Before.Num() - 1; i >= 0; --i)
	{
		if (IConsoleVariable* Found = Setting(Before[i].Key))
		{
			Found->Set(*Before[i].Value, ECVF_SetByConsole);
		}
	}
	Before.Reset();
	for (const FHidden& One : Hidden)
	{
		if (UInstancedStaticMeshComponent* Copies = One.Copies.Get())
		{
			Copies->SetCullDistances(One.From, One.To);
		}
	}
	Hidden.Reset();
}

void AFFCosts::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Trials.IsValidIndex(Trial) || !Views.IsValidIndex(View))
	{
		return;
	}
	if (APlayerController* Eyes = GetWorld()->GetFirstPlayerController(); Eyes && Eyes->GetViewTarget() != Camera)
	{
		Eyes->SetViewTarget(Camera);
	}
	// Walking past, and at the view's own place when the picture is taken: whoever walks sees what flickers and
	// smears, and shadows kept from the picture before help less than when standing still.
	if (FView& Here = Views[View]; Here.bPlayer)
	{
		const APlayerController* Eyes = GetWorld()->GetFirstPlayerController();
		if (!Eyes || !Eyes->GetPawn() || FFReady::Missing(GetWorld()) > 0)
		{
			return;
		}
		Here.bPlayer = false;
		Here.Eye += Eyes->GetPawn()->GetActorLocation();
		Here.On += Eyes->GetPawn()->GetActorLocation();
		Camera->SetActorRotation((Here.On - Here.Eye).Rotation());
	}
	Camera->SetActorLocation(Views[View].Eye + Camera->GetActorRightVector() * (Step * (Drawn - Settle - Measure)));
	const double Now = FPlatformTime::Seconds();
	const double Whole = Now - Last;
	Last = Now;
	if (Drawn < Settle && FFReady::Missing(GetWorld()) > 0 && Now - WaitingSince < Patience)
	{
		// New settings need new shaders: begin again when they are there.
		Drawn = 0;
		return;
	}
	++Drawn;
	if (Drawn > Settle && Drawn <= Settle + Measure)
	{
		TStaticArray<float, 7>& One = Times.AddDefaulted_GetRef();
		One[0] = float(Whole * 1000.0);
		One[1] = FPlatformTime::ToMilliseconds(GGameThreadTime);
		One[2] = FPlatformTime::ToMilliseconds(GRenderThreadTime);
		One[3] = FPlatformTime::ToMilliseconds(GRHIThreadTime);
		One[4] = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		One[5] = float(GNumDrawCallsRHI[0]);
		One[6] = float(GNumPrimitivesDrawnRHI[0]);
	}
	if (Drawn == Settle + Measure)
	{
		const FString Line = FString::Printf(TEXT("%s,%s,%.2f,%.2f,%.2f,%.2f,%.2f,%.0f,%.0f,%.0f,%d\n"), *Views[View].Name, *Trials[Trial].Name,
			Middle(Times, 0), Middle(Times, 1), Middle(Times, 2), Middle(Times, 3), Middle(Times, 4), Middle(Times, 5), Middle(Times, 6), double(FPlatformMemory::GetStats().UsedPhysical) / 1048576.0,
			FFReady::Missing(GetWorld()));
		// Line by line, so that a crash leaves what was measured before it.
		FFileHelper::SaveStringToFile(Line, *(Folder / TEXT("costs.csv")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
		if (Trials[Trial].bPicture)
		{
			const FString File = Folder / FString::Printf(TEXT("%s-%02d.png"), *Views[View].Name, Trial);
			FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(File), false, false);
		}
	}
	if (Drawn == Settle + Measure + Linger && Trials[Trial].bParts)
	{
		UE_LOG(LogFFCosts, Display, TEXT("PARTS %s,%s"), *Views[View].Name, *Trials[Trial].Name);
		GEngine->Exec(GetWorld(), TEXT("ProfileGPU"));
	}
	if (Drawn < Settle + Measure + (Trials[Trial].bParts ? LingerParts : Linger))
	{
		return;
	}
	End();
	if (++Trial == Trials.Num())
	{
		Trial = 0;
		if (++View == Views.Num())
		{
			Leave();
			return;
		}
	}
	Begin();
}

void AFFCosts::Leave()
{
	SetActorTickEnabled(false);
	// What the game really drew with, so that nobody has to trust the settings file.
	FString Said;
	for (const TCHAR* Name : {TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ReflectionQuality"), TEXT("sg.ShadowQuality"),
			TEXT("sg.PostProcessQuality"), TEXT("sg.AntiAliasingQuality"), TEXT("sg.EffectsQuality"), TEXT("sg.FoliageQuality"),
			TEXT("sg.ShadingQuality"), TEXT("sg.ViewDistanceQuality"), TEXT("sg.TextureQuality"), TEXT("sg.ResolutionQuality"),
			TEXT("r.ScreenPercentage"), TEXT("r.AntiAliasingMethod"), TEXT("r.Nanite"), TEXT("r.Shadow.Virtual.Enable"),
			TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("r.ReflectionMethod"), TEXT("r.Lumen.DiffuseIndirect.Allow"),
			TEXT("r.Lumen.Reflections.Allow"), TEXT("r.VolumetricFog"), TEXT("r.VolumetricCloud"), TEXT("t.MaxFPS")})
	{
		const IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(Name);
		Said += FString::Printf(TEXT("%s %s\n"), Name, Found ? *Found->GetString() : TEXT("unknown"));
	}
	const FIntPoint Size = GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport ? GEngine->GameViewport->Viewport->GetSizeXY() : FIntPoint::ZeroValue;
	Said += FString::Printf(TEXT("size %dx%d\ncard %s\n"), Size.X, Size.Y, *GRHIAdapterName);
	// The last file: whoever waits knows that everything is there.
	FFileHelper::SaveStringToFile(Said, *(Folder / TEXT("settings.txt")));
	UKismetSystemLibrary::QuitGame(this, GetWorld()->GetFirstPlayerController(), EQuitPreference::Quit, false);
}
