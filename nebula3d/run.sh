#!/bin/bash
# usage: run.sh <job-name>   (nebula3d/jobs/<job>.sculta -> model; optional <job>.jolt -> photo; <job>.bd -> animation)
set -e; export PATH=$HOME/bin:$PATH; J=$1; D=nebula3d/jobs; mkdir -p out
if [ -f $D/$J.sculta ]; then sculta-3d eval --scene --out out/$J.glb --render out/$J-preview.png --view iso < $D/$J.sculta; fi
if [ -f $D/$J.jolt ]; then (cd out && jolteon eval ../$D/$J.jolt --out $J-render.png); fi
if [ -f $D/$J.bd ]; then bonedry eval $D/$J.bd --out out/$J-anim.glb; fi
ls -la out
