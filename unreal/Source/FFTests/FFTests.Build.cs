using UnrealBuildTool;

public class FFTests : ModuleRules
{
	public FFTests(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink", "FFMenus", "FFPlayer", "InputCore", "RenderCore", "RHI", "Slate", "SlateCore" });
	}
}
