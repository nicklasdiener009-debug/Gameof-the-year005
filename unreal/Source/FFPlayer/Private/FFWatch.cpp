#include "FFWatch.h"

#include "Dom/JsonObject.h"
#include "FFLinkSubsystem.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

bool FFFWatch::Load(const FString& Path)
{
	FString Text;
	TSharedPtr<FJsonObject> File;
	const TSharedPtr<FJsonObject>* Watch = nullptr;
	if (!FFileHelper::LoadFileToString(Text, *Path)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), File) || !File
		|| !File->TryGetObjectField(TEXT("watch"), Watch))
	{
		return false;
	}
	(*Watch)->TryGetBoolField(TEXT("from_middle"), FromMiddle);
	const auto Number = [Watch](const TCHAR* Name, double& Value) { return (*Watch)->TryGetNumberField(Name, Value); };
	return Number(TEXT("east"), East) && Number(TEXT("north"), North) && Number(TEXT("look"), Look)
		&& Number(TEXT("far"), Far) && Number(TEXT("up"), Up) && Number(TEXT("from"), From)
		&& Number(TEXT("to"), To) && Number(TEXT("seconds"), Seconds) && Seconds > 0.0;
}

bool FFFWatch::At(const UFFLinkSubsystem& Game, double Time, FVector& Eyes, FRotator& Way)
{
	const FfFrame* Frame = Game.Frame();
	if (!Frame || Frame->state != FF_PLAYING)
	{
		return false;
	}
	if (!Start)
	{
		Start = FFPlace::Vector(Frame->me.feet);
	}
	const auto Ground = [&Game](const FVector& Place)
	{
		// The library's millimetres: x east, z north.
		const int32 Height = Game.Library().height(Game.Client(), FMath::RoundToInt32(Place.Y * 10.0), FMath::RoundToInt32(Place.X * 10.0));
		return Height / 10.0;
	};
	FVector Middle = (FromMiddle ? FVector::ZeroVector : *Start) + FVector(North, East, 0.0) * 100.0;
	Middle.Z = Ground(Middle);
	// Softly there and back, without a stop that one would notice.
	const double Part = 0.5 - 0.5 * FMath::Cos(Time / Seconds * UE_DOUBLE_TWO_PI);
	const double Angle = FMath::DegreesToRadians(FMath::Lerp(From, To, Part));
	Eyes = Middle + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0) * Far * 100.0;
	// Follows the middle's ground and not its own, or every bump would be felt; but never sinks into a hill.
	Eyes.Z = FMath::Max(Middle.Z + Up * 100.0, Ground(Eyes) + 120.0);
	Way = (Middle + FVector(0.0, 0.0, Look * 100.0) - Eyes).Rotation();
	return true;
}
