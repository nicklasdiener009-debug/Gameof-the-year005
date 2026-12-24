// The birds: does any of them jump, fly into the ground or faster than a bird, and do the crows get away?
#include <cstdio>

#include "FFFlocks.h"

int main()
{
	using namespace FFFlock;
	int Has[4] = {};
	for (int E = -20; E < 20; ++E)
	{
		for (int N = -20; N < 20; ++N)
		{
			++Has[int(Of(E, N, false))];
			if (Of(E, N, true) != Kind::None) return 1;
		}
	}
	std::printf("{\"has\": [%d, %d, %d, %d], \"kinds\": [", Has[0], Has[1], Has[2], Has[3]);
	const double Step = 1.0 / 60;
	for (const Kind What : {Kind::Small, Kind::Crows, Kind::Geese})
	{
		double Fastest = 0, Lowest = 1e9;
		for (uint32_t Flock = 1; Flock < 12; ++Flock)
		{
			for (int Index = 0; Index < Count(What, Flock); ++Index)
			{
				if (Count(What, Flock) > Most) return 2;
				Pose Was = At(What, Flock, Index, 900.0);
				double Along = GeeseAlong(Flock, 900.0);
				for (double T = 900.0 + Step; T < 1300.0; T += Step)
				{
					const Pose Now = At(What, Flock, Index, T);
					const double Next = GeeseAlong(Flock, T);
					if (What != Kind::Geese || Next > Along)
					{
						Fastest = std::max(Fastest, std::hypot(Now.East - Was.East, Now.North - Was.North, Now.Up - Was.Up) / Step);
					}
					Along = Next;
					Lowest = std::min(Lowest, Now.Up);
					Was = Now;
				}
			}
		}
		std::printf("%s{\"fastest\": %f, \"lowest\": %f}", What == Kind::Small ? "" : ", ", Fastest, Lowest);
	}
	double Nearest = 1e9, Fastest = 0, Sits = 0;
	for (int Index = 0; Index < 7; ++Index)
	{
		Pose Was = At(Kind::Crows, 5, Index, 1000.0, 0.0, 1.0);
		Sits += At(Kind::Crows, 5, Index, 1000.0).bFolded;
		for (double T = Step; T < Fled; T += Step)
		{
			const Pose Now = At(Kind::Crows, 5, Index, 1000.0 + T, T, 1.0);
			Fastest = std::max(Fastest, std::hypot(Now.East - Was.East, Now.North - Was.North, Now.Up - Was.Up) / Step);
			Was = Now;
		}
		Nearest = std::min(Nearest, std::hypot(Was.East, Was.North));
	}
	std::printf("], \"away\": %f, \"flight\": %f, \"sits\": %f}\n", Nearest, Fastest, Sits);
	return 0;
}
