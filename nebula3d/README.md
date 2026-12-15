# nebula3d — free "3D without Blender" (CPU only)
Tools (github.com/wrong-nebula): **Sculta** = 3D model from script (.sculta → .glb/.png, ~0.5 s),
**Jolteon** = studio render (.jolt → .png), **Hullyeah** = mesh clean/compress, **BoneDry** = rig + walk/animation (.bd → animated .glb).
Run: Actions → `nebula3d` → job=<name> (files in nebula3d/jobs/). Outputs go to release `studio-debug` as neb-<name>-*.
`anim.html` = three.js page that films an animated .glb (window.render(t) → jpeg), same pattern as other engines.
BlendRelay needs Blender desktop (not used). make-the-film is a Claude skill (already available).
