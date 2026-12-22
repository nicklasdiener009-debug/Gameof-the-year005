using UnrealBuildTool;

public class FactoryFighterTarget : TargetRules
{
	public FactoryFighterTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("FactoryFighter");
	}
}
