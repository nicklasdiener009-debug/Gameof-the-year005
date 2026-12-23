#include "FFLibrary.h"

#include "HAL/PlatformProcess.h"
#include "Misc/Paths.h"

// The library stays loaded until the program ends: a thread of it may still be telling a slow router to close.
FFFLibrary::~FFFLibrary() = default;

FString FFFLibrary::Load()
{
#if PLATFORM_WINDOWS
	const TCHAR* File = TEXT("Win64/ff_game.dll");
#elif PLATFORM_MAC
	const TCHAR* File = TEXT("Mac/libff_game.dylib");
#else
	const TCHAR* File = TEXT("Linux/libff_game.so");
#endif
	const FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Library") / File);
	if (!FPaths::FileExists(Path))
	{
		return FString::Printf(TEXT("The game's library is missing: %s. Run unreal/make.py library."), *Path);
	}
	void* Opened = FPlatformProcess::GetDllHandle(*Path);
	if (!Opened)
	{
		return FString::Printf(TEXT("The game's library doesn't open: %s"), *Path);
	}

	FString Missing;
#define FF_FETCH(Name) \
	Name = reinterpret_cast<decltype(Name)>(FPlatformProcess::GetDllExport(Opened, TEXT("ff_" #Name))); \
	if (!Name) { Missing += TEXT(" ff_" #Name); }
	FF_FUNCTIONS(FF_FETCH)
#undef FF_FETCH

	if (!Missing.IsEmpty() || version() != FF_CLIENT_VERSION)
	{
		const FString Why = Missing.IsEmpty()
			? FString::Printf(TEXT("it has version %u and this game needs %u"), version(), uint32(FF_CLIENT_VERSION))
			: TEXT("it lacks") + Missing;
#define FF_FORGET(Name) Name = nullptr;
		FF_FUNCTIONS(FF_FORGET)
#undef FF_FORGET
		FPlatformProcess::FreeDllHandle(Opened);
		return TEXT("The game's library doesn't fit: ") + Why;
	}
	Handle = Opened;
	return FString();
}
