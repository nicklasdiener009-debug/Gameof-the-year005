#!/bin/sh
# Builds the FactoryDrawing node and puts it where the engine finds it: client/factory/bin/.
#
#     client/factory/rust/build.sh          for this computer
#     client/factory/rust/build.sh mac      for Apple Silicon too; needs cargo-zigbuild
#
# The result is not in git: it can be made again, and it is over the size limit.
set -eu
cd "$(dirname "$0")"
bin=../bin
made=../../../target/factory
mkdir -p $bin
cargo build --release -p ff-factory-node
for f in libff_factory_node.so libff_factory_node.dylib ff_factory_node.dll; do
	if [ -e "$made/release/$f" ]; then cp "$made/release/$f" $bin/; fi
done
if [ "${1:-}" = mac ]; then
	cargo zigbuild --release --target aarch64-apple-darwin -p ff-factory-node
	cp $made/aarch64-apple-darwin/release/libff_factory_node.dylib $bin/
fi
cat > $bin/factory_drawing.gdextension <<'END'
[configuration]
entry_symbol="gdext_rust_init"
compatibility_minimum=4.6

[libraries]
linux.x86_64="res://factory/bin/libff_factory_node.so"
windows.x86_64="res://factory/bin/ff_factory_node.dll"
macos="res://factory/bin/libff_factory_node.dylib"
END
