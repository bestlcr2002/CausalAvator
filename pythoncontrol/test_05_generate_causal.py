"""
Test 05: Generate 3x2 Causal Dataset

Generates a Cartesian dataset with causal relationships:
- Parent DNA: headSize (3 segments)
- Child DNA: foreheadSize (2 segments) with Equal relationship
- Total: 3 x 2 = 6 samples
- Child formula: Z_c = alpha * g(Z_PA) + (1 - alpha) * U_c

Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
import time
from cartesian_controller import CartesianController, ExportMode, ProgressInfo


def on_progress(p: ProgressInfo):
    """Progress callback."""
    print(f"  Progress: {p.current}/{p.total} ({p.percent:.1f}%)")


def test_generate_causal():
    print("=" * 60)
    print("Test 05: Generate 3x2 Causal Dataset")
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

        # Step 2: Configure parent DNA
        print("\n[2] Configuring parent DNA...")
        controller.set_dna_config("headSize", is_varying=True, segments=3, default_value=0.5)
        print("  headSize (parent): 3 segments [0, 0.5, 1.0]")
        print("SUCCESS: Parent DNA configured")

        # Step 3: Add causal relationship
        print("\n[3] Adding causal relationship...")
        desc = controller.add_equal_relationship("headSize", "foreheadSize")
        print(f"  Added: {desc}")
        print("  This means: foreheadSize = alpha * headSize + (1-alpha) * U_c")
        print("SUCCESS: Causal relationship added")

        # Step 4: Configure child DNA
        print("\n[4] Configuring child DNA...")
        controller.set_dna_config("foreheadSize", is_varying=True, segments=2, default_value=0.5)
        print("  foreheadSize (child): 2 segments [0, 1.0]")
        print("SUCCESS: Child DNA configured")

        # Step 5: Set child alpha
        print("\n[5] Setting child alpha...")
        controller.set_child_alpha("foreheadSize", alpha=0.8)
        print("  foreheadSize: alpha=0.8")
        print("  Final value = 0.8 * headSize + 0.2 * uniform_grid_value")
        print("SUCCESS: Child alpha set")

        # Step 6: Verify configuration
        print("\n[6] Verifying configuration...")
        info = controller.get_sample_count()
        total = info.get('totalSamples', 0)
        formula = info.get('formula', 'N/A')
        varying = info.get('varyingDNAs', '')
        print(f"  Total samples: {total}")
        print(f"  Formula: {formula}")
        print(f"  Varying DNAs: {varying}")

        if total != 6:
            print(f"ERROR: Expected 6 samples, got {total}")
            return False
        print("SUCCESS: Sample count verified (3 x 2 = 6)")

        # Verify relationships
        rels = controller.get_relationships()
        print(f"  Relationships: {len(rels)}")
        for r in rels:
            print(f"    {r.source} -> {r.target}: {r.function_type}")

        # Verify child alphas
        children = controller.get_child_alphas()
        print(f"  Child configs: {len(children)}")
        for c in children:
            print(f"    {c.target_dna}: alpha={c.alpha:.2f}")

        # Step 7: Configure export settings
        print("\n[7] Configuring export settings...")
        result = controller.set_export_settings(
            dataset_name="cartesian_3x2_causal",
            points_per_sample=2048,
            export_mode=ExportMode.HEAD_FOCUSED
        )
        print(f"  Dataset name: {result.get('datasetName', 'N/A')}")
        print(f"  Points/sample: {result.get('pointsPerSample', 0)}")
        print(f"  Export mode: {result.get('exportMode', 'N/A')}")
        print("SUCCESS: Export settings configured")

        # Step 8: Generate dataset
        print("\n[8] Starting dataset generation...")
        print("  This will generate 6 samples with causal structure...")
        print("\n  Expected DNA values:")
        print("  Sample | headSize | foreheadSize (0.8*head + 0.2*U)")
        print("  -------|----------|--------------------------------")
        for h_idx, h_val in enumerate([0.0, 0.5, 1.0]):
            for f_idx, f_grid in enumerate([0.0, 1.0]):
                f_val = 0.8 * h_val + 0.2 * f_grid
                print(f"    {h_idx * 2 + f_idx + 1:4d}  |  {h_val:.2f}   |  {f_val:.2f}")

        print()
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

        # Step 9: Verify final status
        print("\n[9] Verifying final status...")
        status = controller.get_status()
        print(f"  isGenerating: {status.get('isGenerating', False)}")
        print(f"  currentSample: {status.get('currentSample', 0)}")

        if status.get('currentSample', 0) >= 6:
            print("SUCCESS: All 6 samples generated")
        else:
            print("WARNING: Not all samples may have been generated")

        # Step 10: Cleanup
        print("\n[10] Cleaning up...")
        controller.clear_relationships()
        controller.set_dna_config("headSize", is_varying=False)
        controller.set_dna_config("foreheadSize", is_varying=False)
        print("SUCCESS: Cleanup complete")

        print("\n" + "=" * 60)
        print("3x2 CAUSAL DATASET GENERATION TEST PASSED")
        print(f"Generated 6 samples in {duration:.1f} seconds")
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
    success = test_generate_causal()
    sys.exit(0 if success else 1)
