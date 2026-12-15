#!/bin/bash
# Builds the 4 free headless 3D tools (wrong-nebula): sculta (model), jolteon (render), hullyeah (mesh clean), bonedry (rig/animate)
set -e
mkdir -p ~/neb && cd ~/neb
for r in sculta jolteon hullyeah bonedry; do [ -d $r ] || git clone -q --depth 1 https://github.com/wrong-nebula/$r; done
(cd jolteon && cargo build -q --release --bin jolteon)
(cd hullyeah && cargo build -q --release)
(cd bonedry && cargo build -q --release)
npm i -g -s sculta-3d >/dev/null
mkdir -p ~/bin && cp jolteon/target/release/jolteon hullyeah/target/release/hullyeah bonedry/target/release/bonedry ~/bin/
echo "$HOME/bin" >> "${GITHUB_PATH:-/dev/null}"
