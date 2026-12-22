using UnrealBuildTool;

public class FFMenus : ModuleRules
{
	public FFMenus(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink" });
		PrivateDependencyModuleNames.AddRange(new[] { "InputCore", "Slate", "SlateCore" });
	}
}
