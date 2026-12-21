#!/bin/sh
# Builds the benchmark for a Mac with Apple Silicon, on Linux.
#
#     bench/build.sh <folder with finished models> <empty folder for the app>
#
# Needs Godot 4.8 as $GODOT with its export templates, cargo-zigbuild and the Rust target
# aarch64-apple-darwin. The app is signed for testing only.
set -eu
cd "$(dirname "$0")"
models=$1
out=$2
repo=$(git rev-parse --show-toplevel)
work=$(mktemp -d)
python3 "$repo/tools/bigfactory/bigfactory.py" "$repo/content/data" --machines 40000 --seed 1 --out "$work/factory.json"
python3 prepare.py "$repo/content/data" "$work/factory.json" project/bench.json
python3 collect.py "$models" project/kit
rm -r "$work"
mkdir -p project/bin
cargo build --release -p ff-factory-bench
cargo zigbuild --release --target aarch64-apple-darwin -p ff-factory-bench
made=$repo/target/factory
cp "$made/release/libff_factory_bench.so" "$made/aarch64-apple-darwin/release/libff_factory_bench.dylib" project/bin/
"$GODOT" --headless --path project --import
"$GODOT" --headless --path project --export-release mac "$out/Factory Benchmark.zip"
