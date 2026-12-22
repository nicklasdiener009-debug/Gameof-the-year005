#pragma once
// What everybody does with their hands, out of what the library tells. Plain C++, tested without the engine
// (unreal/Make/test_people.py).
#include <map>

#include "FFMoves.h"
#include "ff_client.h"

namespace FFPerson
{
	struct Work
	{
		Does What = Does::Nothing;
		double For = 0;   // seconds since it began
		bool bCarries = false;
		float LookUp = 0; // radians
	};

	/// The clock everybody shares, in seconds.
	inline double Now(const FfFrame& Frame) { return (double(Frame.tick) + Frame.tick_part) * 0.05; }

	class Doings
	{
	public:
		/// Once for every frame of the library, or a note is lost.
		void Hear(const FfFrame& Frame);
		/// What somebody else does.
		Work Of(const FfBody& Body, const FfFrame& Frame) const;
		/// What the own hands do.
		Work Own(const FfFrame& Frame) const;

	private:
		Work Noted(uint32_t Player, double Time) const;
		struct Seen { Does What; double Began, Until; };
		std::map<uint32_t, Seen> Lately;
	};
}
