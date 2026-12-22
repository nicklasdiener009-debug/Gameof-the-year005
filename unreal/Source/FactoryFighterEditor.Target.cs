using UnrealBuildTool;

public class FactoryFighterEditorTarget : TargetRules
{
	public FactoryFighterEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("FactoryFighter");
	}
}
