// Lets the bodies of Source/FFCombat follow the recorded duel, and says how well they do. See test_fighters.py.
//     run COSTUME DUEL PICTURES_PER_STEP
#include <cstdio>
#include <fstream>
#include <iterator>

#include "FFReplay.h"

using namespace FFFight;

static std::string Text(const char* File)
{
	std::ifstream In(File);
	return {std::istreambuf_iterator<char>(In), {}};
}

int main(int, char** Args)
{
	Costume Suit;
	Replay Duel;
	if (!Suit.Read(Text(Args[1])) || !Duel.Read(Text(Args[2]))) { return 1; }
	if (Costume().Read("joints 3 root") || Replay().Read("5 5 1")) { return 2; } // a broken file is refused
	const int Pictures = std::atoi(Args[3]);
	const float Time = 1.f / Replay::Rate / Pictures;
	const Shape& S = Suit.Body;
	Shown Both[2] = {Shown(Suit), Shown(Suit)};
	std::array<Place, Bones> Was[2];
	Vec Stood[2][2];
	bool bStood[2][2] = {};
	std::vector<float> Hands, Turns, Cloth;
	float Slide = 0, Limbs = 0, Low = 9;
	bool bNumbers = true;
	size_t Event = 0;
	for (size_t T = 1; T < Duel.Steps.size(); ++T)
	{
		for (int P = 1; P <= Pictures; ++P)
		{
			if (P == Pictures)
			{
				for (; Event < Duel.Events.size() && Duel.Events[Event].Step <= int(T) + 1; ++Event)
				{
					for (int K = 0; K < 2; ++K) { Both[K].Feel(Duel.Events[Event], K); }
				}
			}
			for (int K = 0; K < 2; ++K)
			{
				Shown& One = Both[K];
				One.Go(Duel.Steps[T - 1][K], Duel.Steps[T][K], double(P) / Pictures, Duel.Strike, Time);
				for (const Place& J : One.Wear.Now) { bNumbers &= std::isfinite(J.P.Length()) && std::isfinite(J.R.X.Length()); }
				if (!Duel.Steps[T][K].N[Row::Alive]) { continue; }
				const std::array<Place, Bones>& Now = One.Body.Now;
				Cloth.push_back(One.Wear.Deepest());
				for (int Side = 0; Side < 2; ++Side)
				{
					Hands.push_back(One.Body.Miss[Side]);
					const Vec Ball = One.Body.Ball(Side);
					if (bStood[K][Side] && One.Body.Stands(Side)) { Slide = std::max(Slide, (Ball - Stood[K][Side]).Length()); }
					bStood[K][Side] = One.Body.Stands(Side);
					Stood[K][Side] = Ball;
					Low = std::min(Low, (One.At * Now[Side ? FootR : FootL]).P.Y);
				}
				const auto Limb = [&](int A, int B, float Long) { Limbs = std::max(Limbs, std::abs((Now[A].P - Now[B].P).Length() - Long)); };
				Limb(ArmR, ForeR, S.UpperArm); Limb(ForeR, HandR, S.ForeArm); Limb(ArmL, ForeL, S.UpperArm); Limb(ForeL, HandL, S.ForeArm);
				Limb(ThighL, ShinL, S.Thigh); Limb(ShinL, FootL, S.Shin); Limb(ThighR, ShinR, S.Thigh); Limb(ShinR, FootR, S.Shin);
				for (int B = 1; T > 1 && B < Bones; ++B)
				{
					Turns.push_back(2 * std::acos(std::min(1.f, std::abs((Now[B].R * Was[K][B].R.Back()).ToQuat().W))) / Time);
				}
				Was[K] = Now;
			}
		}
	}
	const auto At = [](std::vector<float>& V, double Part) { std::sort(V.begin(), V.end()); return V[size_t((V.size() - 1) * Part)]; };
	std::printf("{\"numbers\": %s, \"hand_mean\": %f, \"hand_99\": %f, \"hand_worst\": %f, \"slide\": %f, \"limbs\": %f, \"lowest_ankle\": %f, "
	            "\"turn_99\": %f, \"turn_worst\": %f, \"cloth_99\": %f, \"cloth_worst\": %f}\n", bNumbers ? "true" : "false",
	            [&] { double Sum = 0; for (const float H : Hands) { Sum += H; } return Sum / Hands.size(); }(), At(Hands, 0.99), At(Hands, 1),
	            Slide, Limbs, Low, At(Turns, 0.99), At(Turns, 1), At(Cloth, 0.99), At(Cloth, 1));
}
