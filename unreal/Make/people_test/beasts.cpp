// Animals at every gait, on level land and slopes, turning, stopping, falling: do feet stand, do legs reach, does nothing jump?
//   beasts BONES           one line of numbers for each animal, as json
//   beasts BONES film KIND the poses of a short scene, for pictures: per picture and bone turn and place in the world
// BONES: for each kind "name count" and lines "bone parent x y z".
#include <cstdio>
#include <cstring>
#include <fstream>

#include "FFBeast.h"

using namespace FFBeast;
using FFPerson::Pi;

namespace
{
	/// A path with everything in it: stands, walks, trots, gallops, a curve, stands and looks, walks back.
	struct Walker
	{
		double X = 5000, Z = -3000;
		float Yaw = 0.4f, Speed = 0, Clock = 0, Hip = 1;
		void Go(float Time)
		{
			static constexpr float Until[] = {1, 5, 6, 10, 12, 16, 19, 23, 26, 30}, Fast[] = {0, 0.9f, 0.9f, 2.6f, 2.6f, 6.0f, 6.0f, 0, 0.7f, 0}, Turns[] = {0, 0, 0.8f, 0, 0.7f, 0, 0.5f, 0, -0.9f, 0};
			int I = 0;
			while (I < 9 && Clock > Until[I]) { ++I; }
			const float To = Fast[I] * std::sqrt(Hip);
			Speed += FFPerson::Clamp(To - Speed, -7 * Time, 4 * Time);
			Yaw += Turns[I] * Time * (Clock > 21 && Clock < 22 ? 0 : 1);
			X += std::sin(Yaw) * Speed * Time;
			Z += std::cos(Yaw) * Speed * Time;
			Clock += Time;
		}
	};
}

int main(int Count, char** Args)
{
	std::ifstream File(Args[1]);
	Frame Frames[int(Kind::Many)];
	for (int I = 0; I < int(Kind::Many); ++I)
	{
		std::string Name;
		int Many = 0;
		File >> Name >> Many;
		std::vector<Bone> Bones(static_cast<size_t>(Many));
		for (Bone& One : Bones) { File >> One.Name >> One.Parent >> One.At.X >> One.At.Y >> One.At.Z; }
		if (Name != Names[I] || !Frames[I].Read(Bones)) { std::fprintf(stderr, "%s: no skeleton of ours\n", Name.c_str()); return 2; }
	}
	const bool bFilm = Count > 3 && !std::strcmp(Args[2], "film");
	if (!bFilm) { std::printf("["); }
	for (int I = 0; I < int(Kind::Many); ++I)
	{
		if (bFilm && std::strcmp(Args[3], Names[I])) { continue; }
		const Frame& F = Frames[I];
		float Slides = 0, Slips = 0, Spins = 0, Sinks = 0, Airborne = 0, Stands = 0, Mouth = 9, Lies = 0;
		int Pictures = 0;
		for (const float Tilt : {0.f, 0.25f})
		{
			if (bFilm && Tilt > 0) { break; }
			const auto Land = [Tilt](double X, double Z) { return float(Tilt * 0.5 * (std::sin(X * 0.4) + std::cos(Z * 0.37)) / 0.4); };
			Beast B(F, Kind(I), 5);
			Walker W;
			W.Hip = F.Hip;
			std::vector<Place> Before;
			std::array<Vec, 4> Soles{};
			std::array<bool, 4> Stood{};
			const float Time = 1 / (bFilm ? 30.f : 60.f);
			for (int P = 0; W.Clock < (bFilm ? 33.f : 40.f); ++P, ++Pictures)
			{
				W.Go(Time);
				Seen S;
				S.X = W.X;
				S.Z = W.Z;
				S.Y = Land(W.X, W.Z);
				S.Yaw = W.Yaw;
				S.Seconds = Time;
				S.Graze = W.Clock > 28 ? 1.f : 0.f;
				S.bAlert = W.Clock > 20 && W.Clock < 23;
				S.LookAt = 0.9f;
				S.bFalls = W.Clock > (bFilm ? 31 : 36);
				B.Step(S, Land);
				if (bFilm)
				{
					const Place Me{FFPerson::Yawed(W.Yaw), {float(W.X - 5000), float(S.Y), float(W.Z + 3000)}};
					for (const Place& One : B.Now)
					{
						const Place O = Me * One;
						std::printf("%.4f %.4f %.4f %.4f %.4f %.4f %.4f ", O.R.X, O.R.Y, O.R.Z, O.R.W, O.P.X, O.P.Y, O.P.Z);
					}
					std::printf("\n");
					continue;
				}
				if (P > 0)
				{
					for (size_t K = 0; K < B.Now.size(); ++K)
					{
						// Beside the parent, or a turn of the whole body would count for every bone.
						const int Up = F.Bones[K].Parent;
						if (Up < 0 || F.Bones[K].Name.rfind("ear", 0) == 0) { continue; }
						const Quat A = B.Now[size_t(Up)].R.Back() * B.Now[K].R, O = Before[size_t(Up)].R.Back() * Before[K].R;
						Spins = std::max(Spins, (A * O.Back()).Turned().Length() / Time);
						if (!(B.Now[K].P.Length() < 50)) { std::fprintf(stderr, "%s: %s is nowhere\n", Names[I], F.Bones[K].Name.c_str()); return 3; }
					}
					int Up = 0;
					for (size_t L = 0; L < 4; ++L)
					{
						if (F.Leg[L][0] < 0) { continue; }
						if (B.Stands[L] && Stood[L]) { Slides = std::max(Slides, (B.Soles[L] - Soles[L]).Flat()); }
						Up += !B.Stands[L];
					}
					Airborne += W.Speed > 5 * std::sqrt(F.Hip) && Up == (F.Leg[0][0] < 0 ? 2 : 4);
					Slips = std::max(Slips, B.Slipped / F.Hip);
					if (W.Clock > 33 && W.Clock < 36) { Mouth = std::min(Mouth, B.Now[size_t(F.Is[Head])].P.Y / F.Hip); }
					if (W.Clock > 38) { Lies = std::max(Lies, B.Now[size_t(F.Is[Body])].P.Y / F.Hip); }
					for (const Place& One : B.Now) { Sinks = std::max(Sinks, Tilt > 0 ? 0 : -One.P.Y / F.Hip); }
					Stands += Up == 0;
				}
				Before = B.Now;
				Soles = B.Soles;
				Stood = B.Stands;
			}
		}
		if (!bFilm)
		{
			std::printf("%s{\"name\": \"%s\", \"slides\": %.4f, \"slips\": %.4f, \"spins\": %.1f, \"sinks\": %.3f, \"airborne\": %.0f, \"stands\": %.2f, \"head\": %.2f, \"lies\": %.2f}", I ? ",\n" : "", Names[I], double(Slides), double(Slips),
			            double(Spins), double(Sinks), double(Airborne), double(Stands / float(Pictures)), double(Mouth), double(Lies));
		}
	}
	if (!bFilm) { std::printf("]\n"); }
}
