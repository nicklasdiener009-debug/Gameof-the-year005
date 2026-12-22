#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"

/// One thing that a key does. The names are those of settings.key.* in crates/menus/text/settings.json.
struct FFFAction
{
	const TCHAR* Name;
	FKey Key;
	/// The screen of the menus that it opens, or null.
	const TCHAR* Screen = nullptr;
};

namespace FFKeys
{
	/// Only what works already: the settings show exactly these.
	FFPLAYER_API TConstArrayView<FFFAction> All();
	/// By the name of the action, what is written on its key.
	FFPLAYER_API TMap<FString, FString> Labels();
	FFPLAYER_API FKey Of(const TCHAR* Name);
}
