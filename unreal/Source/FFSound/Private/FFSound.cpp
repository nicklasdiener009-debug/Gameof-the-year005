#include "FFSound.h"

#include "Async/Async.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FFLinkSubsystem.h"
#include "FFMicrophone.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, FFSound)
DEFINE_LOG_CATEGORY_STATIC(LogFFSound, Log, All);

static TAutoConsoleVariable<float> Volume(TEXT("ff.Volume"), 1.f, TEXT("How loud everything is, 0 to 1."));
static TAutoConsoleVariable<float> VolumeMachines(TEXT("ff.VolumeMachines"), 1.f, TEXT("How loud the factory is, 0 to 1."));
static TAutoConsoleVariable<float> VolumePeople(TEXT("ff.VolumePeople"), 1.f, TEXT("How loud people and fighting are, 0 to 1."));
static TAutoConsoleVariable<float> VolumeAround(TEXT("ff.VolumeAround"), 1.f, TEXT("How loud weather and surroundings are, 0 to 1."));
static TAutoConsoleVariable<float> VolumeInterface(TEXT("ff.VolumeInterface"), 1.f, TEXT("How loud menus and signals are, 0 to 1."));
static TAutoConsoleVariable<float> VolumeMusic(TEXT("ff.VolumeMusic"), 1.f, TEXT("How loud the music is, 0 to 1."));
static TAutoConsoleVariable<float> VolumeVoices(TEXT("ff.VolumeVoices"), 1.f, TEXT("How loud other players' voices are, 0 to 1. At 0 none are sent here."));
static TAutoConsoleVariable<int32> VoiceOthers(TEXT("ff.VoiceOthers"), 0, TEXT("1: people of other teams nearby are heard, and hear you."));

/// The microphone is always a moment behind the key.
static constexpr double LastWord = 0.2;

void FFFSpeaker::Open(FfSpeaker* New)
{
	Close();
	const FScopeLock Lock(&Using);
	Speaker = New;
}

void FFFSpeaker::Close()
{
	const FScopeLock Lock(&Using);
	if (Speaker)
	{
		CloseWith(Speaker);
		Speaker = nullptr;
	}
}

void FFFSpeaker::Fill(float* Samples, int32 Count)
{
	if (Using.TryLock())
	{
		if (Speaker)
		{
			FillWith(Speaker, Samples, uint32(Count / 2));
			Using.Unlock();
			return;
		}
		Using.Unlock();
	}
	FMemory::Memzero(Samples, Count * sizeof(float));
}

bool UFFSpeaker::Init(int32& SampleRate)
{
	NumChannels = 2;
	SampleRate = 48000;
	return true;
}

int32 UFFSpeaker::OnGenerateAudio(float* Out, int32 Count)
{
	if (Speaker)
	{
		Speaker->Fill(Out, Count);
	}
	else
	{
		FMemory::Memzero(Out, Count * sizeof(float));
	}
	return Count;
}

AFFSound::AFFSound()
{
	PrimaryActorTick.bCanEverTick = false;
	Card = CreateDefaultSubobject<UFFSpeaker>(TEXT("Card"));
	RootComponent = Card;
	Card->SetAutoActivate(false);
	// Places are worked out already.
	Card->bAllowSpatialization = false;
	Card->bIsUISound = true;
}

AFFSound* AFFSound::Of(const UWorld* World)
{
	const TActorIterator<AFFSound> Found(World);
	return Found ? *Found : nullptr;
}

void AFFSound::BeginPlay()
{
	Super::BeginPlay();
	UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	const TCHAR* Options = FCommandLine::Get();
	const bool bSilent = FParse::Param(Options, TEXT("nosound")) || (FApp::IsUnattended() && !FParse::Param(Options, TEXT("FFSound")));
	if (bSilent || !Link || !Link->Client())
	{
		return;
	}
	Library = &Link->Library();
	const auto Open = Library->sound_open;
	Making = Async(EAsyncExecution::ThreadPool, [Open]
	{
		FMade Made;
		Made.Sound = Open(&Made.Speaker);
		return Made;
	});
	Listening = Link->OnFrame.AddUObject(this, &AFFSound::OnFrame);
}

void AFFSound::EndPlay(const EEndPlayReason::Type Why)
{
	if (UFFLinkSubsystem* Link = GetGameInstance() ? GetGameInstance()->GetSubsystem<UFFLinkSubsystem>() : nullptr)
	{
		Link->OnFrame.Remove(Listening);
	}
	Microphone.Reset();
	Card->Stop();
	if (Speaker)
	{
		Speaker->Close();
	}
	if (Making.IsValid())
	{
		const FMade Made = Making.Get();
		Library->sound_close(Made.Sound);
		Library->speaker_close(Made.Speaker);
		Making.Reset();
	}
	if (Sound)
	{
		Library->sound_close(Sound);
		Sound = nullptr;
	}
	Super::EndPlay(Why);
}

void AFFSound::OnFrame(const FfFrame&)
{
	if (Making.IsValid() && Making.IsReady())
	{
		const FMade Made = Making.Get();
		Making.Reset();
		if (!Made.Sound)
		{
			UE_LOG(LogFFSound, Error, TEXT("The sounds can't be made."));
			return;
		}
		Sound = Made.Sound;
		Speaker = MakeShared<FFFSpeaker>(Library->speaker_fill, Library->speaker_close);
		Speaker->Open(Made.Speaker);
		Card->Speaker = Speaker;
		Card->Start();
		UE_LOG(LogFFSound, Display, TEXT("The sounds are ready."));
	}
	if (!Sound)
	{
		return;
	}
	FVector At = FVector::ZeroVector;
	FRotator Way = FRotator::ZeroRotator;
	if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Player->GetPlayerViewPoint(At, Way);
	}
	const double Now = FPlatformTime::Seconds();
	FfHears Hears = {};
	Hears.size = sizeof(Hears);
	Hears.seconds = Before > 0.0 ? float(FMath::Min(Now - Before, 1.0)) : 0.f;
	Before = Now;
	Hears.eye = {At.Y / 100.0, At.Z / 100.0, At.X / 100.0};
	Hears.turn = float(FMath::DegreesToRadians(Way.Yaw));
	Hears.wind = Wind;
	Hears.night = Night;
	Hears.rain = Rain;
	Hears.music = VolumeMusic.GetValueOnGameThread();
	// Quiet while the person is in another program.
	Hears.all = FApp::HasFocus() ? Volume.GetValueOnGameThread() : 0.f;
	Hears.people = People * VolumePeople.GetValueOnGameThread();
	Hears.factory = Factory * VolumeMachines.GetValueOnGameThread();
	Hears.around = Around * VolumeAround.GetValueOnGameThread();
	Hears.menus = Menus * VolumeInterface.GetValueOnGameThread();
	const UFFLinkSubsystem* Link = GetGameInstance()->GetSubsystem<UFFLinkSubsystem>();
	Hears.scene = Link->IsMenu() ? 1u : 0u;
	Hears.voices = VolumeVoices.GetValueOnGameThread();
	Hears.others = VoiceOthers.GetValueOnGameThread() != 0 ? 1u : 0u;
	Speak(Link->Client());
	Library->sound_hear(Sound, Link->Client(), &Hears);
}

void AFFSound::Talk(bool bNow)
{
	if (bTalks && !bNow)
	{
		TalksUntil = FPlatformTime::Seconds() + LastWord;
	}
	bTalks = bNow;
}

void AFFSound::Speak(FfClient* Client)
{
	const bool bNow = (bTalks || FPlatformTime::Seconds() < TalksUntil) && FApp::HasFocus();
	if (bNow && !Microphone)
	{
		Microphone = MakeShared<FFFMicrophone>();
	}
	if (!Microphone)
	{
		return;
	}
	Microphone->Want(bNow);
	uint32 Channels = 0, Rate = 0;
	// Also when nobody talks: what was heard then is thrown away here.
	Microphone->Take(Said, Channels, Rate);
	if (!bNow && !bSpoke)
	{
		return;
	}
	const int32 Heard = Library->sound_speak(Sound, Client, Said.GetData(), size_t(Said.Num()), Channels, Rate, bNow ? 1u : 0u);
	bSpoke = bNow;
	if (!bWarned && (Heard == FF_NO_SUCH_THING || Microphone->IsMissing()))
	{
		bWarned = true;
		UE_LOG(LogFFSound, Warning, TEXT("The microphone gives nothing: none is there, or the system doesn't let the game use it."));
	}
}

void AFFSound::Play(const ANSICHAR* Name, float Strength)
{
	if (Sound && Library->sound_play(Sound, Name, nullptr, Strength) == FF_NO_SUCH_THING)
	{
		UE_LOG(LogFFSound, Warning, TEXT("There is no sound %hs"), Name);
	}
}

void AFFSound::PlayAt(const ANSICHAR* Name, const FVector& At, float Strength)
{
	const FfPoint Place = {At.Y / 100.0, At.Z / 100.0, At.X / 100.0};
	if (Sound && Library->sound_play(Sound, Name, &Place, Strength) == FF_NO_SUCH_THING)
	{
		UE_LOG(LogFFSound, Warning, TEXT("There is no sound %hs"), Name);
	}
}
