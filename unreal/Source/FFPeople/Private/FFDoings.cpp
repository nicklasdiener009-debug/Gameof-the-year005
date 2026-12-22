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
		if (FF_BODY_SAYS) { return; }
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
#if FF_BODY_SAYS
		return Told(Body, Now(Frame));
#else
		return Noted(Body.player, Now(Frame));
#endif
	}

	Work Doings::Own(const FfFrame& Frame) const
	{
		if (Frame.me.player < 0) { return {}; }
#if FF_BODY_SAYS
		return Told(Frame.me, Now(Frame));
#else
		return Noted(uint32_t(Frame.me.player), Now(Frame));
#endif
	}
}
