using UnrealBuildTool;

public class FactoryFighter : ModuleRules
{
	public FactoryFighter(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new[] { "FFLink", "FFMenus", "FFPlayer", "FFSound", "InputCore", "MoviePlayer", "Slate", "SlateCore" });
	}
}
