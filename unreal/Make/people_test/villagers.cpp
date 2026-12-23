// The villagers over an hour: nobody jumps or turns at once, and where does everybody go? The second is held against
// the walls of the places by test_people.py.
#include <cstdio>

#include "FFVillagers.h"

int main()
{
	using namespace FFVillage;
	std::printf("[");
	for (int bTown = 0; bTown < 2; ++bTown)
	{
		double Fastest = 0, Turning = 0, Walking = 0, Seen = 0;
		std::printf("%s{\"rounds\": [", bTown ? ", " : "");
		for (int Index = 0; Index < Count(bTown); ++Index)
		{
			const Round& Is = bTown ? Town[Index] : Village[Index];
			std::printf("%s[", Index ? ", " : "");
			for (int I = 0; I < Is.Count; ++I)
			{
				std::printf("%s[%f, %f]", I ? ", " : "", Is.At[I].East, Is.At[I].North);
			}
			std::printf("]");
			for (uint32_t Place = 1; Place < 4; ++Place)
			{
				const double Step = 1.0 / 30;
				Pose Was = At(bTown, Place, Index, 5000.0);
				for (double T = 5000.0 + Step; T < 5600.0; T += Step)
				{
					const Pose Now = At(bTown, Place, Index, T);
					Fastest = std::max(Fastest, std::hypot(Now.East - Was.East, Now.North - Was.North) / Step);
					Turning = std::max(Turning, std::abs(std::remainder(Now.Heading - Was.Heading, 6.283185307179586)) / Step);
					Walking += Now.bWalks;
					Seen += 1;
					Was = Now;
				}
			}
		}
		std::printf("], \"fastest\": %f, \"turning\": %f, \"walking\": %f}", Fastest, Turning, Walking / Seen);
	}
	std::printf("]\n");
}
