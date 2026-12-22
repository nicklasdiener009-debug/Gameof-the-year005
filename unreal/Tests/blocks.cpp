// Reads a .ffblocks file as the game does: blocks <file> <kinds> <blocks> <spots>
#include "FFBlocksFile.h"

#include <cstdio>
#include <fstream>
#include <iterator>

int main(int Count, char** Args)
{
	if (Count != 5) return 1;
	std::ifstream File(Args[1], std::ios::binary);
	std::vector<uint8_t> Bytes((std::istreambuf_iterator<char>(File)), {});
	FFBlocksFile::All All;
	if (!FFBlocksFile::Read(Bytes.data(), Bytes.size(), All)) return std::puts("not whole"), 1;
	if (All.Kinds.size() != std::stoul(Args[2]) || All.Blocks.size() != std::stoul(Args[3]) || All.Spots.size() != std::stoul(Args[4])) return std::puts("wrong numbers"), 1;
	for (const auto& One : All.Blocks)
	{
		if (One.High.X - One.Low.X > 300000 || One.Low.Y < -5000 || One.High.Y > 60000) return std::puts("a block out of place"), 1;
	}
	// Cut short anywhere, or longer than it says, it is refused and nothing breaks.
	FFBlocksFile::All Broken;
	for (size_t Size = 0; Size < Bytes.size(); Size += Size < 300 ? 1 : 37)
	{
		const std::vector<uint8_t> Cut(Bytes.begin(), Bytes.begin() + long(Size));
		if (FFBlocksFile::Read(Cut.data(), Size, Broken)) return std::puts("took a broken file"), 1;
	}
	Bytes.push_back(0);
	return FFBlocksFile::Read(Bytes.data(), Bytes.size(), Broken) ? 1 : 0;
}
