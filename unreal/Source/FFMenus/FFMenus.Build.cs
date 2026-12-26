using System.IO;
using UnrealBuildTool;

/// Paints what crates/menus draws. Its library is loaded while running, so the project
/// compiles without it; only its header is needed.
public class FFMenus : ModuleRules
{
	public FFMenus(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink", "InputCore" });
		PrivateDependencyModuleNames.AddRange(new[] { "ApplicationCore", "Json", "RHI", "RenderCore", "Slate", "SlateCore", "UMG" });

		// From where FFLink takes the library.
		string Core = System.Environment.GetEnvironmentVariable("FF_CORE") ?? Path.Combine(ModuleDirectory, "../../..");
		string Header = Path.GetFullPath(Path.Combine(Core, "crates/menus/include"));
		if (!File.Exists(Path.Combine(Header, "ff_menus.h")))
		{
			throw new BuildException("ff_menus.h is missing in " + Header);
		}
		PrivateIncludePaths.Add(Header);

		string Name = Target.Platform == UnrealTargetPlatform.Win64 ? "ff_game.dll"
			: Target.Platform == UnrealTargetPlatform.Mac ? "libff_game.dylib" : "libff_game.so";
		string Library = Path.GetFullPath(Path.Combine(ModuleDirectory, "../../Library", Target.Platform.ToString(), Name));
		if (File.Exists(Library))
		{
			RuntimeDependencies.Add(Library);
		}
	}
}
