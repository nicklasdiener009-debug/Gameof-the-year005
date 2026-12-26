// A tree starts upright, only ever tips further until it lands, and comes to rest on its slope; bits of a rock land.
#include "FFFall.h"

#include <cstdio>

int main()
{
	using namespace FFFall;
	const double Rest = RestOn(0, 8);
	if (std::abs(Rest - 90) > 1e-9 || RestOn(2, 8) >= 80 || RestOn(-2, 8) <= 100) return std::puts("rests wrong on a slope"), 1;
	double Last = -1;
	for (double T = 0; T <= Hit; T += .01)
	{
		if (Tilt(T, Rest) < Last) return std::puts("tips back"), 1;
		Last = Tilt(T, Rest);
	}
	if (Tilt(0, Rest) != 0 || Tilt(Hit * .5, Rest) > 15 || std::abs(Tilt(Hit, Rest) - Rest) > .01 || std::abs(Tilt(Hit + 2, Rest) - Rest) > .01) return std::puts("falls at the wrong time"), 1;
	if (Sunk(Lies, Lies, Gone) != 0 || Sunk(Gone, Lies, Gone) != 1) return std::puts("sinks at the wrong time"), 1;
	for (int i = 0; i < Bits; ++i)
	{
		const Bit End = BitAt(i, 1.0), Late = BitAt(i, 4.0);
		if (End.Up > 1e-9 || End.Out != Late.Out || End.Size < .3 || End.Size > .6 || BitAt(i, .2).Up <= 0) return std::puts("a bit doesn't land"), 1;
	}
	std::puts("fine");
}
