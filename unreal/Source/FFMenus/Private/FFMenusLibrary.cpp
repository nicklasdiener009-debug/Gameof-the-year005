#include "FFMenusLibrary.h"

#include "HAL/PlatformProcess.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY(LogFFMenus);

FFFMenusLibrary::~FFFMenusLibrary()
{
	if (Handle)
	{
		FPlatformProcess::FreeDllHandle(Handle);
	}
}

FString FFFMenusLibrary::Load()
{
#if PLATFORM_WINDOWS
	const TCHAR* File = TEXT("Win64/ff_menus.dll");
#elif PLATFORM_MAC
	const TCHAR* File = TEXT("Mac/libff_menus.dylib");
#else
	const TCHAR* File = TEXT("Linux/libff_menus.so");
#endif
	const FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Library") / File);
	if (!FPaths::FileExists(Path))
	{
		return FString::Printf(TEXT("The library of the menus is missing: %s"), *Path);
	}
	void* Opened = FPlatformProcess::GetDllHandle(*Path);
	if (!Opened)
	{
		return FString::Printf(TEXT("The library of the menus doesn't open: %s"), *Path);
	}

	FString Wrong;
#define FFM_FETCH(Name) \
	Name = reinterpret_cast<decltype(Name)>(FPlatformProcess::GetDllExport(Opened, TEXT("ffm_" #Name))); \
	if (!Name) { Wrong += TEXT(" ffm_" #Name); }
	FFM_FUNCTIONS(FFM_FETCH)
#undef FFM_FETCH
	if (!Wrong.IsEmpty())
	{
		Wrong = TEXT("it lacks") + Wrong;
	}
	else if (version() != FFM_VERSION)
	{
		Wrong = FString::Printf(TEXT("it has version %u and this game needs %u"), version(), uint32(FFM_VERSION));
	}
	if (!Wrong.IsEmpty())
	{
		FPlatformProcess::FreeDllHandle(Opened);
		return TEXT("The library of the menus doesn't fit: ") + Wrong;
	}
	Handle = Opened;
	return FString();
}
