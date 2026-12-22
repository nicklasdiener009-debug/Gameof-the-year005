#include "FFKeys.h"

#include "Algo/Find.h"

TConstArrayView<FFFAction> FFKeys::All()
{
	static const FFFAction Actions[] = {
		{TEXT("move_forward"), EKeys::W},
		{TEXT("move_left"), EKeys::A},
		{TEXT("move_back"), EKeys::S},
		{TEXT("move_right"), EKeys::D},
		{TEXT("jump"), EKeys::SpaceBar},
		{TEXT("sprint"), EKeys::LeftShift},
		{TEXT("build_menu"), EKeys::B, TEXT("build_menu")},
		{TEXT("bag"), EKeys::Tab, TEXT("bag")},
		{TEXT("planner"), EKeys::P, TEXT("planner")},
		{TEXT("stage"), EKeys::J, TEXT("stage")},
		{TEXT("health"), EKeys::H, TEXT("health")},
		{TEXT("help"), EKeys::F1, TEXT("notebook")},
		{TEXT("menu"), EKeys::Escape, TEXT("settings")},
		{TEXT("build_place"), EKeys::LeftMouseButton},
		{TEXT("build_cancel"), EKeys::RightMouseButton},
		{TEXT("build_rotate"), EKeys::R},
		{TEXT("build_grid"), EKeys::G},
		{TEXT("build_lock"), EKeys::C},
		{TEXT("build_raise"), EKeys::PageUp},
		{TEXT("build_lower"), EKeys::PageDown},
		{TEXT("build_pick"), EKeys::MiddleMouseButton},
		{TEXT("build_remove"), EKeys::X},
		{TEXT("build_many"), EKeys::LeftControl},
		{TEXT("interact"), EKeys::E},
	};
	return Actions;
}

TMap<FString, FString> FFKeys::Labels()
{
	TMap<FString, FString> Labels;
	for (const FFFAction& Action : All())
	{
		Labels.Add(Action.Name, Action.Key.GetDisplayName(false).ToString());
	}
	return Labels;
}

FKey FFKeys::Of(const TCHAR* Name)
{
	const FFFAction* Found = Algo::FindByPredicate(All(), [Name](const FFFAction& Action) { return FCString::Strcmp(Action.Name, Name) == 0; });
	return Found ? Found->Key : EKeys::Invalid;
}
