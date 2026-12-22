#pragma once
#include "CoreMinimal.h"

class UWorld;

namespace FFReady
{
	/// How many models, pictures and shaders of this world are still coarse, a placeholder or on
	/// their way. For whoever takes pictures.
	FFLINK_API int32 Missing(const UWorld* World);
}
