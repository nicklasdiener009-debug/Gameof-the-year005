#include "FFDoings.h"

namespace FFPerson
{
	namespace
	{
		/// So long somebody is shown at it after a single thing they did, in seconds.
		constexpr double ShownFor = 1.0;
	}

	void Doings::Hear(const FfFrame& Frame)
	{
		const double Time = Now(Frame);
		for (auto One = Lately.begin(); One != Lately.end();)
		{
			One = Time >= One->second.Until || Time < One->second.Began ? Lately.erase(One) : std::next(One);
		}
		for (size_t I = 0; I < Frame.note_count; ++I)
		{
			const FfNote& Note = Frame.notes[I];
			const Does What = Note.what == FF_WAS_PLACED ? Does::Building : Note.what == FF_WAS_REMOVED ? Does::TakingAway : Does::Nothing;
			if (What == Does::Nothing) { continue; }
			// The next thing of the same kind goes on in the same rhythm.
			const auto Is = Lately.find(Note.player);
			if (Is != Lately.end() && Is->second.What == What) { Is->second.Until = Time + ShownFor; }
			else { Lately[Note.player] = {What, Time, Time + ShownFor}; }
		}
	}

	Work Doings::Noted(uint32_t Player, double Time) const
	{
		const auto Is = Lately.find(Player);
		if (Is == Lately.end() || Time >= Is->second.Until) { return {}; }
		return {Is->second.What, std::max(0.0, Time - Is->second.Began)};
	}

	Work Doings::Of(const FfBody& Body, const FfFrame& Frame) const
	{
		// When FfBody says it itself (doing, doing_since, in_hand, look_up), this is all, and `Hear` is only for the own hands:
		//     const Does What = Body.doing < uint32_t(Does::Many) ? Does(Body.doing) : Does::Nothing;
		//     return {What, std::max(0.0, Now(Frame) - double(Body.doing_since) * 0.05), What == Does::Carrying, Body.look_up};
		return Noted(Body.player, Now(Frame));
	}

	Work Doings::Own(const FfFrame& Frame) const
	{
		// The player's area will say it exactly, in FFDoing.h of FFLink. Until then the same notes as for everybody else.
		return Frame.me.player < 0 ? Work{} : Noted(uint32_t(Frame.me.player), Now(Frame));
	}
}
