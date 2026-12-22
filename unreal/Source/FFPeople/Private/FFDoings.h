#pragma once
// What everybody does with their hands, out of what the library tells: the only file of this module that knows how the
// library says it. Plain C++, tested without the engine (unreal/Make/test_people.py).
#include <type_traits>

#include "FFMoves.h"
#include "ff_client.h"

namespace FFPerson
{
	struct Work
	{
		Does What = Does::Nothing;
		double For = 0;       // seconds since it began
		bool bCarries = false;
		float LookUp = 0;     // radians
		int32_t InHand = -1;  // the item, -1 for none
		uint32_t At = 0;      // the entity that the hands are at, 0 for none
	};

	/// The clock everybody shares, in seconds.
	inline double Now(const FfFrame& Frame) { return (double(Frame.tick) + Frame.tick_part) * 0.05; }

	/// The library says degrees, up is positive; drawing counts in radians.
	inline float LooksUp(float Degrees) { return Degrees * (Whole / 360); }

	/// Out of a body that says it itself.
	template <class Body> Work Told(const Body& Is, double Time)
	{
		Work Now;
		Now.What = uint32_t(Is.doing) < uint32_t(Does::Many) ? Does(uint32_t(Is.doing)) : Does::Nothing;
		Now.For = std::max(0.0, Time - double(Is.doing_since) * 0.05);
		Now.bCarries = Now.What == Does::Carrying;
		if constexpr (requires { Is.look_up; }) { Now.LookUp = LooksUp(Is.look_up); } // the own eyes are the camera
		Now.InHand = int32_t(Is.in_hand);
		Now.At = uint32_t(Is.at);
		return Now;
	}

	/// What somebody else does.
	inline Work Of(const FfBody& Body, const FfFrame& Frame) { return Told(Body, Now(Frame)); }
	/// What the own hands do.
	inline Work Own(const FfFrame& Frame) { return Frame.me.player < 0 ? Work{} : Told(Frame.me, Now(Frame)); }
}
