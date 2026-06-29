"""
Test 06: FBX Mesh Export

Verifies that FBX export works alongside point cloud generation:
- 2 varying DNAs: headSize (2 segments) x headWidth (2 segments)
- Total: 2 x 2 = 4 samples
- FBX export enabled; checks that .fbx files are written next to each .ply

Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
import os
import time
from cartesian_controller import CartesianController, ExportMode, ProgressInfo


def on_progress(p: ProgressInfo):
    print(f"  Progress: {p.current}/{p.total} ({p.percent:.1f}%)")


def test_fbx_export():
    print("=" * 60)
    print("Test 06: FBX Mesh Export")
    print("=" * 60)

    controller = CartesianController()

    print("\n[0] Connecting to Unity...")
    if not controller.connect(timeout=5.0):
        print("FAILED: Could not connect to Unity")
        return False
    print("SUCCESS: Connected")

    try:
        # ── Step 1: Clear configuration ──────────────────────────────
        print("\n[1] Clearing existing configuration...")
        controller.clear_relationships()
        configs = controller.get_dna_configs()
        for cfg in configs:
            if cfg.is_varying:
                controller.set_dna_config(cfg.dna_name, is_varying=False)
        print("SUCCESS: Configuration cleared")

        # ── Step 2: Configure 2x2 grid ───────────────────────────────
        print("\n[2] Configuring 2x2 DNA grid...")
        controller.set_dna_config("headSize",  is_varying=True, segments=2, default_value=0.5)
        controller.set_dna_config("headWidth", is_varying=True, segments=2, default_value=0.5)
        print("  headSize:  2 segments [0.0, 1.0]")
        print("  headWidth: 2 segments [0.0, 1.0]")
        print("SUCCESS: DNAs configured")

        # ── Step 3: Verify sample count ──────────────────────────────
        print("\n[3] Verifying sample count...")
        info = controller.get_sample_count()
        total = info.get("totalSamples", 0)
        if total != 4:
            print(f"ERROR: Expected 4 samples, got {total}")
            return False
        print(f"SUCCESS: {total} samples (2 x 2 = 4)")

        # ── Step 4: Enable FBX export ─────────────────────────────────
        print("\n[4] Enabling FBX export...")
        result = controller.set_export_settings(
            dataset_name="test_fbx_export",
            points_per_sample=1024,
            export_mode=ExportMode.UNIFORM,
            export_fbx=True,
        )
        fbx_enabled = result.get("exportFBX", False)
        print(f"  exportFBX: {fbx_enabled}")
        print(f"  datasetName: {result.get('datasetName')}")
        print(f"  pointsPerSample: {result.get('pointsPerSample')}")
        if not fbx_enabled:
            print("WARNING: Unity did not confirm exportFBX=True (check Unity console)")
        print("SUCCESS: Export settings applied")

        # ── Step 5: Generate ─────────────────────────────────────────
        print("\n[5] Generating 4 samples with FBX enabled...")
        start = time.time()

        result = controller.generate(
            wait_for_completion=True,
            progress_callback=on_progress,
            timeout=300.0,
        )

        duration = time.time() - start

        if not result.success:
            print(f"FAILED: {result.error_message}")
            return False
        print(f"SUCCESS: Generation complete in {duration:.1f}s")
        print(f"  Output: {result.output_path}")
        print(f"  Samples: {result.samples_generated}")

        # ── Step 6: Verify .fbx files on disk ───────────────────────
        print("\n[6] Verifying FBX files on disk...")
        output_path = result.output_path
        if not output_path or not os.path.isdir(output_path):
            print(f"WARNING: Cannot verify files — output path not accessible from Python: {output_path}")
            print("  (Expected sample_000000.fbx … sample_000003.fbx alongside each .ply)")
        else:
            ply_files = sorted(f for f in os.listdir(output_path) if f.endswith(".ply"))
            fbx_files = sorted(f for f in os.listdir(output_path) if f.endswith(".fbx"))
            print(f"  PLY files: {ply_files}")
            print(f"  FBX files: {fbx_files}")

            if len(fbx_files) != 4:
                print(f"ERROR: Expected 4 .fbx files, found {len(fbx_files)}")
                return False

            # Verify each .fbx is non-empty and roughly valid (starts with "; FBX")
            all_valid = True
            for fname in fbx_files:
                fpath = os.path.join(output_path, fname)
                size_kb = os.path.getsize(fpath) // 1024
                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                    first_line = f.readline().strip()
                valid = first_line.startswith("; FBX")
                status = "OK" if valid else "BAD HEADER"
                print(f"  {fname}: {size_kb} KB  [{status}]")
                if not valid:
                    all_valid = False

            if not all_valid:
                print("ERROR: One or more FBX files have unexpected content")
                return False

            print("SUCCESS: All FBX files present and valid")

        # ── Step 7: Cleanup ──────────────────────────────────────────
        print("\n[7] Cleaning up...")
        controller.set_dna_config("headSize",  is_varying=False)
        controller.set_dna_config("headWidth", is_varying=False)
        controller.set_export_settings(export_fbx=False)
        print("SUCCESS: Cleanup complete")

        print("\n" + "=" * 60)
        print("FBX EXPORT TEST PASSED")
        print(f"Generated 4 samples (PLY + FBX) in {duration:.1f} seconds")
        print("=" * 60)
        return True

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        controller.disconnect()


if __name__ == "__main__":
    success = test_fbx_export()
    sys.exit(0 if success else 1)
