#pragma once
// What everybody does with their hands, out of what the library tells: the only file of this module that knows how the
// library says it. Plain C++, tested without the engine (unreal/Make/test_people.py).
#include <map>
#include <type_traits>

#include "FFMoves.h"
#include "ff_client.h"

/// THE SWITCH. 1 as soon as FfBody and FfMe of ff_client.h have the fields that `Told` reads. Until then building and
/// taking away are guessed from the notes of the frame, and nobody looks up, holds or climbs anything.
#define FF_BODY_SAYS 0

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

	/// Up is positive. A number with a point is radians, a whole one parts of 65536 of a turn, like every turn of the library.
	template <class T> float LooksUp(T Look)
	{
		if constexpr (std::is_floating_point_v<T>) { return float(Look); }
		else { return float(int16_t(uint16_t(Look))) * (Whole / 65536); }
	}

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
		struct Heard { Does What; double Began, Until; };
		std::map<uint32_t, Heard> Lately;
	};
}
