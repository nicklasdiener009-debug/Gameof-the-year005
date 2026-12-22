using System.IO;
using UnrealBuildTool;

/// The only module that touches the Rust library. It is loaded while running, so the project
/// compiles without it; only its header is needed.
public class FFLink : ModuleRules
{
	public FFLink(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });

		PrivateDependencyModuleNames.AddRange(new[] { "RHI" });

		// FF_CORE names another checkout of this repository to take the library from.
		string Core = System.Environment.GetEnvironmentVariable("FF_CORE") ?? Path.Combine(ModuleDirectory, "../../..");
		string Header = Path.GetFullPath(Path.Combine(Core, "crates/client-core/include"));
		if (!File.Exists(Path.Combine(Header, "ff_client.h")))
		{
			throw new BuildException("ff_client.h is missing in " + Header);
		}
		PublicSystemIncludePaths.Add(Header);

		string Name = Target.Platform == UnrealTargetPlatform.Win64 ? "ff_client_core.dll"
			: Target.Platform == UnrealTargetPlatform.Mac ? "libff_client_core.dylib" : "libff_client_core.so";
		string Library = Path.GetFullPath(Path.Combine(ModuleDirectory, "../../Library", Target.Platform.ToString(), Name));
		if (File.Exists(Library))
		{
			RuntimeDependencies.Add(Library);
		}
	}
}
