#pragma once
#include "Containers/Array.h"
#include "Containers/UnrealString.h"
#include "ff_draw.h"

/// A made-up line of hearths beside the yard, to look at the drawing without the client core:
/// -FFFactorySample, and -FFFactorySample=40000 for so many hearths, to measure.
struct FFFactorySample
{
	FFFactorySample(const FString& Marks, double Time, double Step);

	FfDraw Draw = {};

private:
	TArray<FfBatch> Batches;
	TArray<FfRow> Rows;
	TArray<FfPile> Piles;
	TArray<FfGood> Goods;
};
