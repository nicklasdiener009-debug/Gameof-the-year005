// Reads things.bin as the game does. Given the counts that land.json names:
//     things <things.bin> oak=49590 pine=60016 ...
#include "FFThingsFile.h"

#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <map>

int main(int Count, char** Args)
{
	std::ifstream File(Args[1], std::ios::binary);
	std::vector<uint8_t> Bytes((std::istreambuf_iterator<char>(File)), {});
	std::vector<FFThingsFile::Kind> Kinds;
	if (!FFThingsFile::Read(Bytes.data(), Bytes.size(), Kinds)) return std::puts("not whole"), 1;
	std::map<std::string, size_t> Found;
	for (const auto& Kind : Kinds)
	{
		Found[Kind.Name] = Kind.Things.size();
		for (const auto& T : Kind.Things)
		{
			if (!(std::abs(T.X) <= 409600 && std::abs(T.Y) <= 409600 && T.Yaw >= 0 && T.Yaw < 360 && T.Size > 0.02 && T.Size < 4)) return std::puts("a thing off the map"), 1;
		}
	}
	for (int i = 2; i < Count; ++i)
	{
		const std::string Want = Args[i];
		const size_t Cut = Want.find('=');
		if (Found[Want.substr(0, Cut)] != std::stoul(Want.substr(Cut + 1))) return std::printf("wrong: %s\n", Args[i]), 1;
	}
	// Cut short anywhere, or longer than it says, it is refused and nothing breaks.
	std::vector<FFThingsFile::Kind> Broken;
	for (size_t Size = 0; Size < Bytes.size(); Size += Size < 300 ? 1 : 99991)
	{
		if (FFThingsFile::Read(Bytes.data(), Size, Broken)) return std::puts("took a broken file"), 1;
	}
	Bytes.push_back(0);
	return FFThingsFile::Read(Bytes.data(), Bytes.size(), Broken) ? 1 : 0;
}
