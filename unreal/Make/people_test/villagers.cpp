// The villagers over a morning, and over a whole day: nobody jumps or turns at once, and where does everybody go? The second is held against
// the walls of the places by test_people.py.
#include <cstdio>

#include "FFVillagers.h"

int main()
{
	using namespace FFVillage;
	std::printf("[");
	for (const Kinds Kind : {Kinds::Village, Kinds::Town, Kinds::Farm})
	{
		double Fastest = 0, Turning = 0, Walking = 0, Seen = 0;
		std::printf("%s{\"rounds\": [", Kind != Kinds::Village ? ", " : "");
		for (int Index = 0; Index < Count(Kind); ++Index)
		{
			const Round& Is = RoundOf(Kind, Index);
			std::printf("%s[", Index ? ", " : "");
			for (int I = 0; I < Is.Count; ++I)
			{
				std::printf("%s[%f, %f]", I ? ", " : "", Is.At[I].East, Is.At[I].North);
			}
			std::printf("]");
			for (uint32_t Place = 1; Place < 4; ++Place)
			{
				const double Step = 1.0 / 30;
				Pose Was = At(Kind, Place, Index, 5000.0, -1.0);
				for (double T = 5000.0 + Step; T < 5600.0; T += Step)
				{
					const Pose Now = At(Kind, Place, Index, T, -1.0);
					Fastest = std::max(Fastest, std::hypot(Now.East - Was.East, Now.North - Was.North) / Step);
					Turning = std::max(Turning, std::abs(std::remainder(Now.Heading - Was.Heading, 6.283185307179586)) / Step);
					Walking += Now.bWalks;
					Seen += 1;
					Was = Now;
				}
			}
		}
		// The whole day: how many are out at noon, talk in the evening and are out at night.
		double DayFastest = 0, DayTurning = 0;
		int Noon = 0, Talk = 0, Night = 0;
		std::printf("], \"evenings\": [");
		for (int Index = 0; Index < Count(Kind); ++Index)
		{
			if (Kind != Kinds::Farm && Index < Count(Kind) - 1)
			{
				const Evening& Is = EveningOf(Kind, Index);
				std::printf("%s[", Index ? ", " : "");
				for (int I = 0; I < Is.Count; ++I)
				{
					std::printf("%s[%f, %f]", I ? ", " : "", Is.At[I].East, Is.At[I].North);
				}
				std::printf("]");
			}
			// Dawn of the fourth day is where the clock of the world stands at 3 * 2880 - 405.
			const double Dawn = 3 * DayLong - 405.0, Step = 0.05;
			Pose Was = At(Kind, 2, Index, Dawn, 0.0);
			for (double T = Step; T < 2 * DayLong; T += Step)
			{
				const Pose Now = At(Kind, 2, Index, Dawn + T, std::fmod(T, DayLong));
				if (!Was.bGone && !Now.bGone)
				{
					DayFastest = std::max(DayFastest, std::hypot(Now.East - Was.East, Now.North - Was.North) / Step);
					DayTurning = std::max(DayTurning, std::abs(std::remainder(Now.Heading - Was.Heading, 6.283185307179586)) / Step);
				}
				Was = Now;
			}
			const auto Then = [&](double Hour) { return At(Kind, 2, Index, Dawn + SinceDawn(Hour), SinceDawn(Hour)); };
			const Pose Late = Then(21.2);
			Noon += !Then(12.0).bGone;
			Night += !Then(2.0).bGone;
			Talk += !Late.bGone && !Late.bWalks && std::hypot(Late.East, Late.North) < 3.0;
		}
		std::printf("], \"day\": {\"fastest\": %f, \"turning\": %f, \"noon\": %d, \"talk\": %d, \"night\": %d}", DayFastest, DayTurning, Noon, Talk, Night);
		int Alike = 0;
		for (uint32_t Place = 1; Place < 40; ++Place)
		{
			for (int A = 0; A < Count(Kind); ++A)
			{
				const Clothes One = ClothesOf(Place, uint32_t(A));
				// Nothing under a hood's cape, and no beard on a woman.
				Alike += One.Looks == Face::Woman && One.Chin >= 0;
				Alike += One.Head == int(Folk::Hood) && One.Back >= 0 && One.Back != int(Folk::Bundle);
				for (int B = 0; B < A; ++B)
				{
					const Clothes Two = ClothesOf(Place, uint32_t(B));
					Alike += One.Head == Two.Head && One.Back == Two.Back && One.Hips == Two.Hips && One.Dye[0] == Two.Dye[0] && One.Dye[1] == Two.Dye[1];
				}
			}
		}
		std::printf(", \"alike\": %d", Alike);
		std::printf(", \"fastest\": %f, \"turning\": %f, \"walking\": %f}", Fastest, Turning, Walking / Seen);
	}
	std::printf("]\n");

	// A wall across every way: round it by a point 3 m to the side, never turning or jumping at once.
	const auto Round = [](const Point& A, const Point& B)
	{
		return std::vector<Point>{A, {(A.East + B.East) / 2 + 3.0, (A.North + B.North) / 2}, B};
	};
	const double Step = 1.0 / 30;
	for (int Index = 0; Index < Count(Kinds::Village); ++Index)
	{
		Pose Was = At(Kinds::Village, 1, Index, 5000.0, -1.0, Round);
		for (double T = 5000.0 + Step; T < 5300.0; T += Step)
		{
			const Pose Now = At(Kinds::Village, 1, Index, T, -1.0, Round);
			if (!Was.bGone && !Now.bGone && std::hypot(Now.East - Was.East, Now.North - Was.North) / Step > 3.0)
			{
				return 1;
			}
			Was = Now;
		}
	}
	// The same wall comes while they are on their way: they go over there and don't jump, and are on the way again soon.
	const Straight Before;
	for (int Index = 0; Index < Count(Kinds::Village); ++Index)
	{
		for (double Wall = 5000.0; Wall < 5100.0; Wall += 7.0)
		{
			FFAnimal::Aside Beside;
			Point Was{};
			for (double T = Wall - 1.0; T < Wall + 14.0; T += Step)
			{
				const Pose Now = T < Wall ? At(Kinds::Village, 1, Index, T, -1.0, Before) : At(Kinds::Village, 1, Index, T, -1.0, Round);
				Beside.Step(Now.East, Now.North, 3.2, Step);
				const Point Shown{Now.East + Beside.East, Now.North + Beside.North};
				if (T > Wall - 0.9 && std::hypot(Shown.East - Was.East, Shown.North - Was.North) / Step > 4.5) { return 3; }
				Was = Shown;
			}
			// Who has a long way round to go in the time of a short leg may run a little behind.
			if (std::hypot(Beside.East, Beside.North) > 0.6) { return 4; }
		}
	}
	// No way: not to be seen.
	const auto None = [](const Point&, const Point&) { return std::vector<Point>{}; };
	return At(Kinds::Village, 1, 0, 5000.0, -1.0, None).bGone ? 0 : 2;
}
