#include "FFWalk.h"

#include "Dom/JsonObject.h"
#include "FFLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

bool FFFWalk::Load()
{
	FString Path = FPaths::ProjectDir() / TEXT("Data/walk.json");
	FParse::Value(FCommandLine::Get(), TEXT("FFWalkFile="), Path);
	FString Text;
	TSharedPtr<FJsonObject> File;
	if (!FFileHelper::LoadFileToString(Text, *Path)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), File) || !File)
	{
		return false;
	}
	const FVector Yard = FFPlace::Vector(FFPlace::Yard());
	const auto Place = [&Yard](const TSharedPtr<FJsonObject>& From, const TCHAR* Field)
	{
		const TArray<TSharedPtr<FJsonValue>>& V = From->GetArrayField(Field);
		return Yard + FFPlace::Vector(FFPlace::FromModel(V[0]->AsNumber(), V[1]->AsNumber(), V[2]->AsNumber()));
	};
	Seconds = File->GetNumberField(TEXT("seconds"));
	for (const TSharedPtr<FJsonValue>& Moment : File->GetArrayField(TEXT("pictures")))
	{
		Pictures.Add(Moment->AsNumber());
	}
	for (const TSharedPtr<FJsonValue>& Value : File->GetArrayField(TEXT("way")))
	{
		const TSharedPtr<FJsonObject> Point = Value->AsObject();
		Way.Add({Point->GetNumberField(TEXT("at")), Place(Point, TEXT("feet")), Place(Point, TEXT("eyes_on"))});
	}
	return Way.Num() >= 2;
}

void FFFWalk::At(double Time, FVector& Feet, FVector& EyesOn) const
{
	int32 I = 0;
	while (I < Way.Num() - 2 && Time > Way[I + 1].At)
	{
		++I;
	}
	const FPoint& Before = Way[FMath::Max(I - 1, 0)];
	const FPoint& From = Way[I];
	const FPoint& To = Way[I + 1];
	const FPoint& After = Way[FMath::Min(I + 2, Way.Num() - 1)];
	const double Long = To.At - From.At;
	const double Part = FMath::Clamp((Time - From.At) / Long, 0.0, 1.0);
	const auto Between = [&](FVector FPoint::* What)
	{
		const FVector Leaving = (To.*What - Before.*What) * (Long / (To.At - Before.At));
		const FVector Arriving = (After.*What - From.*What) * (Long / (After.At - From.At));
		return FMath::CubicInterp(From.*What, Leaving, To.*What, Arriving, Part);
	};
	Feet = Between(&FPoint::Feet);
	EyesOn = Between(&FPoint::EyesOn);
}
