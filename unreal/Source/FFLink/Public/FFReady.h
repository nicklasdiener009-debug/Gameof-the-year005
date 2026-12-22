#pragma once
#include "CoreMinimal.h"

class AActor;
class UWorld;

namespace FFReady
{
	/// How many models, pictures and shaders of this world are still coarse, a placeholder or on
	/// their way. For whoever takes pictures.
	FFLINK_API int32 Missing(const UWorld* World);

	/// So many things of this actor are still on their way, and count as missing until it says 0.
	FFLINK_API void Wait(const AActor* Who, int32 Left);
}
