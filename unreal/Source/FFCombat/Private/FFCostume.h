#pragma once
// What a fighter wears, on the body that FFBodyPose worked out: fingers and toes, hip plates that a thigh lifts, and
// cloth that swings and stays outside the legs. Only to look at. Plain C++, tested without the engine
// (unreal/Make/test_fighters.py). The files it reads are made by unreal/Make/fighter_files.py.
#include "FFBodyPose.h"

namespace FFFight
{
	/// One suit of armour, once for everybody who wears it.
	struct Costume
	{
		struct Joint { std::string Name; int Parent = -1; Place Rest; };
		/// A leg or a trunk that cloth lies on: thicker at one end.
		struct Limb { std::string Name; int From = -1, To = -1; Vec A, B; float RA = 0, RB = 0; };
		struct Point
		{
			int Joint, Anchor, Up = -1, Down = -1, Left = -1, Right = -1, Top = -1;
			Place AtAnchor;
			Vec Out;                   // away from the body, beside the anchor
			Rot Turn;                  // from the frame of the cloth to the joint
			float Gap = 0, Tether = 0;
			std::vector<int> Limbs;
		};
		struct Link { int A, B; float Long, Hard; };
		struct Plate { int Joint, Hip, Thigh; Vec Knee; float Out0, Forward0; std::vector<Vec> Corners; };

		Shape Body;
		std::vector<Joint> Joints;     // parents first
		std::vector<int> Own;          // for each joint: its Bone, or -1
		std::vector<Place> Beside;     // for each joint: where it is on its parent, with the fingers closed
		std::vector<Limb> Limbs;       // the last one lies between the thighs
		std::vector<Point> Cloth;
		std::vector<Link> Links;
		std::vector<Plate> Plates;
		float Between = 0, CoatA = 0, CoatB = 0;

		/// False when the text is not one of our files.
		bool Read(const std::string& Text);
		int Find(const std::string& Name) const;

	private:
		void Weave(const std::vector<std::string>& Names);
	};

	/// One fighter's own cloth and plates.
	class Dressed
	{
	public:
		explicit Dressed(const Costume& InCostume);
		void Reset() { Fresh = true; }
		/// One picture later. `Body` in the space of the body, `At` where that stands in the world.
		void Step(const std::array<Place, Bones>& Body, const Place& At, float Time);

		/// Every joint in the space of the body.
		std::vector<Place> Now;
		/// How deep the deepest point of the cloth lies inside a limb, in metres. For the test.
		float Deepest() const;

	private:
		void Hang(float Time);
		void Solve(float Time, int Rounds);

		const Costume& C;
		bool Fresh = true;
		Place Was;
		std::vector<Vec> P, Before, Goal, Out;
		struct Bar { Vec A, B; };
		std::vector<Bar> Bars;
		struct Hinge { float Side = 0, Forward = 0; Vec Push; };
		std::vector<Hinge> Hinges;
	};
}
