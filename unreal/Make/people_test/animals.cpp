// The animals in their yards over an hour: do they stay inside, walk no faster than they may, and never jump?
#include <cstdio>

#include "FFAnimalMoves.h"

int main()
{
	using namespace FFAnimal;
	const struct { Kind What; double Half; } Yards[] = {{Kind::Sheep, 8.0}, {Kind::Goose, 2.5}, {Kind::Dog, 3.0}};
	std::printf("[");
	for (int Y = 0; Y < 3; ++Y)
	{
		const Habit Is = Of(Yards[Y].What);
		double Out = -1e9, Fastest = 0, Turning = 0, Gait = 0, Walking = 0, Seen = 0, Rests = 0, Early = 1e9;
		for (uint32_t Yard = 1; Yard < 6; ++Yard)
		{
			for (int Index = 0; Index < Is.Count; ++Index)
			{
				const double Step = 1.0 / 30;
				double Up = -1e9; // when it last lay
				Pose Was = At(Yards[Y].What, Yard, Index, Yards[Y].Half, 5000.0);
				for (double T = 5000.0 + Step; T < 5600.0; T += Step)
				{
					const Pose Now = At(Yards[Y].What, Yard, Index, Yards[Y].Half, T);
					Out = std::max(Out, std::max(std::abs(Now.East), std::abs(Now.North)) - (Yards[Y].Half - Is.Wall));
					Fastest = std::max(Fastest, std::hypot(Now.East - Was.East, Now.North - Was.North) / Step / Is.Speed);
					Turning = std::max(Turning, std::abs(std::remainder(Now.Heading - Was.Heading, 6.283185307179586)) / Step);
					Gait = std::max(Gait, Now.Gait);
					Walking += Now.Gait > 0.05;
					Seen += 1;
					Rests += Now.Rest > 0;
					if (Now.Rest > 0) { Up = T; }
					if (Now.Gait > 0.001) { Early = std::min(Early, T - Up); }
					Was = Now;
				}
			}
		}
		std::printf("%s{\"out\": %f, \"fastest\": %f, \"turning\": %f, \"gait\": %f, \"walking\": %f, \"rests\": %f, \"early\": %f}", Y ? ", " : "", Out, Fastest, Turning, Gait, Walking / Seen, Rests / Seen, Early);
	}
	std::printf("]\n");
}
