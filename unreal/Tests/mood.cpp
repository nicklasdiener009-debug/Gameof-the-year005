// The clock goes round without a jump, and clouds never make light.
#include "FFMood.h"

#include <cstdio>

#define CHECK(What) if (!(What)) return std::printf("line %d: %s\n", __LINE__, #What), 1

int main()
{
	FFDay Day;
	CHECK(!Day.Good());
	const auto Add = [&Day](float Hour, float Lux) { FFMood M; M.Lux = Lux; M.Fog.R = Lux / 10.f; Day.Hours.push_back({Hour, M}); };
	Add(1, 1.5f);
	Add(6, 9);
	Add(13, 21);
	Add(21.6f, 1);
	CHECK(Day.Good());
	Day.Overcast.Lux = 4;
	CHECK(Day.At(13, 0, 0, 0, 0).Lux == 21);
	CHECK(Day.At(13, 0, 0.4f, 0, 0).Lux == 21);
	// Midnight lies between the last and the first.
	CHECK(Day.At(23.99f, 1, 0, 0, 0).Lux > 1 && Day.At(0, 1, 0, 0, 0).Lux < 1.5f);
	for (int i = 0; i < 24000; ++i)
	{
		const float Hour = i / 1000.f, Next = (i + 1) % 24000 / 1000.f;
		const FFMood A = Day.At(Hour, 0, 0, 0, 0), B = Day.At(Next, 0, 0, 0, 0);
		CHECK(std::fabs(A.Lux - B.Lux) < 0.01f && std::fabs(A.Fog.R - B.Fog.R) < 0.001f);
		for (float Night : {0.f, 1.f}) CHECK(Day.At(Hour, Night, 1, 1, 0).Lux <= A.Lux);
	}
	CHECK(Day.At(13, 0, 1, 1, 0).Lux == 4);
	CHECK(Day.At(13, 0, 0, 0, 1).Air == 6);
	// Spring and summer leave the light as it is; winter dims it and takes colour; no jump as autumn goes into winter.
	const FFMood Noon = Day.At(13, 0, 0, 0, 0);
	CHECK(FFMood::Season(Noon, 0, 0).Lux == Noon.Lux && FFMood::Season(Noon, 0, 0).Air == Noon.Air);
	CHECK(FFMood::Season(Noon, 1, 1).Lux < Noon.Lux && FFMood::Season(Noon, 1, 1).Colour < Noon.Colour);
	CHECK(FFMood::Season(Noon, 1, 0).Air > Noon.Air && FFMood::Season(Noon, 1, 0).Lux == Noon.Lux);
	CHECK(std::fabs(FFMood::Season(Noon, 1, 0.001f).Air - FFMood::Season(Noon, 1, 0).Air) < 0.01f);
	std::swap(Day.Hours[0], Day.Hours[1]);
	CHECK(!Day.Good());
	return 0;
}
