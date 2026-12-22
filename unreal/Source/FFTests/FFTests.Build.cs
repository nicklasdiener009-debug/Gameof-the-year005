using UnrealBuildTool;

public class FFTests : ModuleRules
{
	public FFTests(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink", "FFPlayer", "RenderCore", "RHI" });
	}
}
