// FFCover.h and FFGrowth.h for Python: a library with two functions, used by land.py.
#include "FFGrowth.h"
#include "FFTileShape.h"

#include <cstring>

using namespace FFGrowth;

extern "C"
{
	int ff_point() { return sizeof(Point) / sizeof(float); }
	int ff_sprout() { return sizeof(Sprout); }
	int ff_plants() { return PlantCount; }
	const char* ff_plant(int K) { return Plants[K].Name; }
	float ff_reach(int Band) { return Reach[Band]; }
	float ff_square(int Band) { return Square[Band]; }

	/// The colours of a region: ground, rock, grass, leaf, needle.
	const float* ff_look(int Region) { return LookOf(Region).Ground; }

	/// What lies on a tile. `Out` has room for Points * Points.
	void ff_cover(const Tile* T, Point* Out)
	{
		const std::vector<Point> All = Of(*T);
		std::memcpy(Out, All.data(), All.size() * sizeof(Point));
	}

	/// What grows in one square; how many there are. Only `Room` of them are written.
	int ff_grow(const Tile* T, const Point* Cover, int Band, int Row, int Column, Sprout* Out, int Room)
	{
		std::vector<Sprout> All;
		Grow(*T, Cover, Band, Row, Column, All);
		std::memcpy(Out, All.data(), std::min(size_t(Room), All.size()) * sizeof(Sprout));
		return int(All.size());
	}
}
