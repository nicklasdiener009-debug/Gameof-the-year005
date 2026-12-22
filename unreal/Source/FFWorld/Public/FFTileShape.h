#pragma once
// The shape of one tile of land, from the tables of ff_client.h. Plain C++, so that it is
// tested without the engine (unreal/Tests/tile.cpp).
//
// A body walks on two flat triangles in every square, split from its south-west to its
// north-east corner. With `Step` 1 these are drawn exactly, or feet sink in or hover.
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace FFTileShape
{
	constexpr int Points = 65, Waters = 17;
	/// Centimetres between two points of the ground, and of the water.
	constexpr float Cell = 200.f, WaterCell = 800.f;
	/// With one more row on every side, for the light at the edge. The corners don't count.
	constexpr int Wide = Points + 2;

	/// X north, Y east, from the tile's south-west corner; Z up from the map's zero; in cm.
	struct Corner
	{
		float X, Y, Z;
		float Nx, Ny, Nz;
		/// How much litter, earth, stones and damp the ground's material shows, 0 to 1.
		float Lies[4];
	};

	struct Shape
	{
		std::vector<Corner> Corners;
		/// Three for a triangle. Seen from above they go clockwise, which is Unreal's front.
		std::vector<uint32_t> Triangles;
	};

	/// Litter, earth, stones, damp for each kind of ground, in the order of FfTile.ground.
	inline const float* Lies(uint8_t Kind)
	{
		static const float Table[][4] = {
			{0, 0, 0, 0}, {.85f, .1f, 0, 0}, {.35f, .15f, 0, 0}, {0, .15f, .8f, 0}, {0, .55f, .35f, 0}, {0, .9f, .1f, 0},
			{0, .2f, .8f, .35f}, {0, .7f, 0, .8f}, {0, 0, 0, 0}, {0, 0, .9f, 0}, {0, .4f, .6f, 0}, {0, 0, .9f, 0}};
		return Table[Kind < sizeof(Table) / sizeof(Table[0]) ? Kind : 0];
	}

	inline void Square(std::vector<uint32_t>& Out, uint32_t SouthWest, uint32_t SouthEast, uint32_t NorthWest, uint32_t NorthEast)
	{
		Out.insert(Out.end(), {SouthWest, SouthEast, NorthEast, SouthWest, NorthEast, NorthWest});
	}

	/// `Heights` is Wide * Wide metres, rows from south to north; `Kinds` is Points * Points.
	/// `Step` is 1, 2, 4 or 8: every how many points one is taken. Around the tile hangs an edge
	/// that hides the gap to a neighbour with another step.
	inline Shape Ground(const float* Heights, const uint8_t* Kinds, int Step)
	{
		Shape Out;
		const int Side = (Points - 1) / Step + 1;
		const auto At = [Heights](int Row, int Column) { return Heights[(Row + 1) * Wide + Column + 1]; };
		Out.Corners.reserve(Side * Side + 4 * Side);
		Out.Triangles.reserve(6 * (Side - 1) * (Side + 3));
		for (int R = 0; R < Side; ++R)
		{
			for (int C = 0; C < Side; ++C)
			{
				const int Row = R * Step, Column = C * Step;
				// Metres of rise for each metre north and east.
				const float North = (At(Row + 1, Column) - At(Row - 1, Column)) / 4, East = (At(Row, Column + 1) - At(Row, Column - 1)) / 4;
				const float Long = std::sqrt(North * North + East * East + 1);
				Corner One = {Row * Cell, Column * Cell, At(Row, Column) * 100, -North / Long, -East / Long, 1 / Long, {}};
				const float* Kind = Lies(Kinds[Row * Points + Column]);
				// Where it is steep the earth slides off and stone shows.
				const float Steep = std::sqrt(North * North + East * East);
				const float Bare = Steep < .7f ? 0 : Steep > 1.2f ? .85f : (Steep - .7f) * 1.7f;
				for (int K = 0; K < 4; ++K)
				{
					One.Lies[K] = Kind[K] * (1 - Bare) + (K == 2 ? Bare : 0);
				}
				Out.Corners.push_back(One);
			}
		}
		for (int R = 0; R + 1 < Side; ++R)
		{
			for (int C = 0; C + 1 < Side; ++C)
			{
				const uint32_t Q = R * Side + C;
				Square(Out.Triangles, Q, Q + 1, Q + Side, Q + Side + 1);
			}
		}
		// The edge that hangs down, seen from outside: south, east, north, west.
		const float Hang = 100.f * (1 + Step);
		for (int Edge = 0; Edge < 4; ++Edge)
		{
			const uint32_t First = uint32_t(Out.Corners.size());
			for (int I = 0; I < Side; ++I)
			{
				const int J = Side - 1 - I;
				const uint32_t Top = Edge == 0 ? I : Edge == 1 ? I * Side + Side - 1 : Edge == 2 ? (Side - 1) * Side + J : J * Side;
				Corner Low = Out.Corners[Top];
				Low.Z -= Hang;
				Out.Corners.push_back(Low);
				if (I)
				{
					const uint32_t Before = Edge == 0 ? Top - 1 : Edge == 1 ? Top - Side : Edge == 2 ? Top + 1 : Top + Side;
					Out.Triangles.insert(Out.Triangles.end(), {Before, First + I - 1, First + I, Before, First + I, Top});
				}
			}
		}
		return Out;
	}

	/// `Levels` is Waters * Waters metres; what lies below `Dry` metres is no water. A square with
	/// a dry corner has none. Without any water the shape is empty.
	inline Shape Water(const float* Levels, float Dry)
	{
		Shape Out;
		std::vector<int64_t> Known(Waters * Waters, -1);
		const auto Take = [&](int Row, int Column)
		{
			int64_t& Number = Known[Row * Waters + Column];
			if (Number < 0)
			{
				Number = int64_t(Out.Corners.size());
				Out.Corners.push_back({Row * WaterCell, Column * WaterCell, Levels[Row * Waters + Column] * 100, 0, 0, 1, {}});
			}
			return uint32_t(Number);
		};
		for (int R = 0; R + 1 < Waters; ++R)
		{
			for (int C = 0; C + 1 < Waters; ++C)
			{
				bool Wet = true;
				for (const int I : {R * Waters + C, R * Waters + C + 1, (R + 1) * Waters + C, (R + 1) * Waters + C + 1})
				{
					Wet = Wet && Levels[I] > Dry;
				}
				if (Wet)
				{
					const uint32_t A = Take(R, C), B = Take(R, C + 1), D = Take(R + 1, C), E = Take(R + 1, C + 1);
					Square(Out.Triangles, A, B, D, E);
				}
			}
		}
		return Out;
	}

	/// Every how many points one is drawn for a tile that lies `Away` tiles off, or 0 for not at all.
	inline int StepAt(int Away)
	{
		return Away <= 2 ? 1 : Away <= 5 ? 2 : Away <= 10 ? 4 : Away <= 18 ? 8 : 0;
	}
}
