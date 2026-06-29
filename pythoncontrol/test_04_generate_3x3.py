"""
Test 04: Generate 3x3 Pure Cartesian Dataset

Generates a pure Cartesian product dataset with:
- 2 DNAs: headSize (3 segments) x headWidth (3 segments)
- Total: 3 x 3 = 9 samples
- No causal relationships

Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
import time
from cartesian_controller import CartesianController, ExportMode, ProgressInfo


def on_progress(p: ProgressInfo):
    """Progress callback."""
    print(f"  Progress: {p.current}/{p.total} ({p.percent:.1f}%)")


def test_generate_3x3():
    print("=" * 60)
    print("Test 04: Generate 3x3 Pure Cartesian Dataset")
    print("=" * 60)

    controller = CartesianController()

    print("\n[0] Connecting to Unity...")
    if not controller.connect(timeout=5.0):
        print("FAILED: Could not connect to Unity")
        return False
    print("SUCCESS: Connected")

    try:
        # Step 1: Clear everything
        print("\n[1] Clearing existing configuration...")
        controller.clear_relationships()

        # Reset all DNAs
        configs = controller.get_dna_configs()
        for cfg in configs:
            if cfg.is_varying:
                controller.set_dna_config(cfg.dna_name, is_varying=False)
        print("SUCCESS: Configuration cleared")

        # Step 2: Configure DNAs for 3x3
        print("\n[2] Configuring DNAs for 3x3 grid...")
        controller.set_dna_config("headSize", is_varying=True, segments=3, default_value=0.5)
        controller.set_dna_config("headWidth", is_varying=True, segments=3, default_value=0.5)
        print("  headSize: 3 segments [0, 0.5, 1.0]")
        print("  headWidth: 3 segments [0, 0.5, 1.0]")
        print("SUCCESS: DNAs configured")

        # Step 3: Verify sample count
        print("\n[3] Verifying sample count...")
        info = controller.get_sample_count()
        total = info.get('totalSamples', 0)
        formula = info.get('formula', 'N/A')
        varying = info.get('varyingDNAs', '')
        print(f"  Total samples: {total}")
        print(f"  Formula: {formula}")
        print(f"  Varying DNAs: {varying}")

        if total != 9:
            print(f"ERROR: Expected 9 samples, got {total}")
            return False
        print("SUCCESS: Sample count verified (3 x 3 = 9)")

        # Step 4: Configure export settings
        print("\n[4] Configuring export settings...")
        result = controller.set_export_settings(
            dataset_name="cartesian_3x3_pure",
            points_per_sample=2048,
            export_mode=ExportMode.UNIFORM
        )
        print(f"  Dataset name: {result.get('datasetName', 'N/A')}")
        print(f"  Points/sample: {result.get('pointsPerSample', 0)}")
        print(f"  Export mode: {result.get('exportMode', 'N/A')}")
        print("SUCCESS: Export settings configured")

        # Step 5: Generate dataset
        print("\n[5] Starting dataset generation...")
        print("  This will generate 9 samples...")
        start_time = time.time()

        result = controller.generate(
            wait_for_completion=True,
            progress_callback=on_progress,
            timeout=300.0
        )

        duration = time.time() - start_time

        if result.success:
            print(f"\nSUCCESS: Generation completed!")
            print(f"  Samples generated: {result.samples_generated}")
            print(f"  Output path: {result.output_path}")
            print(f"  Duration: {duration:.1f} seconds")
        else:
            print(f"\nFAILED: {result.error_message}")
            return False

        # Step 6: Verify final status
        print("\n[6] Verifying final status...")
        status = controller.get_status()
        print(f"  isGenerating: {status.get('isGenerating', False)}")
        print(f"  currentSample: {status.get('currentSample', 0)}")

        if status.get('currentSample', 0) >= 9:
            print("SUCCESS: All 9 samples generated")
        else:
            print("WARNING: Not all samples may have been generated")

        # Step 7: Cleanup
        print("\n[7] Cleaning up...")
        controller.set_dna_config("headSize", is_varying=False)
        controller.set_dna_config("headWidth", is_varying=False)
        print("SUCCESS: Cleanup complete")

        print("\n" + "=" * 60)
        print("3x3 PURE CARTESIAN GENERATION TEST PASSED")
        print(f"Generated 9 samples in {duration:.1f} seconds")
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
    success = test_generate_3x3()
    sys.exit(0 if success else 1)
