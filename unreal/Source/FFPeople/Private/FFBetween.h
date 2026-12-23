#pragma once
// A body is worked out 30 times a second or less, and drawn at every picture: here it goes from the last pose to the next.
// Place and bones go together, so a foot that stands in both stands in between, too. The price is one pose of delay.
// Plain C++, tested without the engine (unreal/Make/test_people.py).
#include <vector>

#include "FFPersonMath.h"

namespace FFPerson
{
	/// Seconds between two poses of somebody who is so many metres away.
	inline float PoseEvery(double Away) { return Away < 30 ? 1.f / 30 : 1.f / 10; }

	struct Stand
	{
		double X = 0, Y = 0, Z = 0;
		float Yaw = 0;
		std::vector<Place> Bones; // in the space of the body
	};

	class InBetween
	{
	public:
		/// What is shown now.
		Stand Now;

		/// A new pose, to be reached in so many seconds; 0 at once.
		void Next(double X, double Y, double Z, float Yaw, const std::vector<Place>& Bones, float InSeconds)
		{
			std::swap(Was, Now);
			To.X = X;
			To.Y = Y;
			To.Z = Z;
			To.Yaw = Yaw;
			To.Bones = Bones;
			Seconds = InSeconds;
			Gone = 0;
			if (Was.Bones.size() != Bones.size()) { Seconds = 0; }
			Pass(0);
		}

		void Pass(float Time)
		{
			Gone += Time;
			const float T = Seconds > 0 ? Clamp(Gone / Seconds, 0, 1) : 1;
			if (T >= 1) { Now = To; return; }
			Now.X = Was.X + (To.X - Was.X) * T;
			Now.Y = Was.Y + (To.Y - Was.Y) * T;
			Now.Z = Was.Z + (To.Z - Was.Z) * T;
			Now.Yaw = Was.Yaw + Wrap(To.Yaw - Was.Yaw) * T;
			Now.Bones.resize(To.Bones.size());
			for (size_t B = 0; B < To.Bones.size(); ++B)
			{
				Now.Bones[B] = {Was.Bones[B].R.To(To.Bones[B].R, T), Was.Bones[B].P.To(To.Bones[B].P, T)};
			}
		}

	private:
		Stand Was, To;
		float Seconds = 0, Gone = 0;
	};
}
