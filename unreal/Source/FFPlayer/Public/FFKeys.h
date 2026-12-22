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
	/// Gives an action another key and keeps it for the next time. An action that had this key gets
	/// the old one of the first, so that none is left without. False: Escape and what it does stay.
	FFPLAYER_API bool Set(const TCHAR* Name, FKey Key);
	/// Every action gets its first key back.
	FFPLAYER_API void Reset();
}
