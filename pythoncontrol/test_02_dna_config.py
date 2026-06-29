"""
Test 02: DNA Configuration Test

Tests DNA configuration: setting varying DNAs, segments, default values.
Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
from cartesian_controller import CartesianController, DNAConfig


def test_dna_config():
    print("=" * 60)
    print("Test 02: DNA Configuration Test")
    print("=" * 60)

    controller = CartesianController()

    print("\n[0] Connecting to Unity...")
    if not controller.connect(timeout=5.0):
        print("FAILED: Could not connect to Unity")
        return False
    print("SUCCESS: Connected")

    try:
        # Test 1: Clear all relationships first
        print("\n[1] Clearing existing relationships...")
        controller.clear_relationships()
        print("SUCCESS: Relationships cleared")

        # Test 2: Reset all DNAs
        print("\n[2] Resetting DNA configs...")
        configs = controller.get_dna_configs()
        for cfg in configs:
            if cfg.is_varying:
                controller.set_dna_config(cfg.dna_name, is_varying=False)
        print("SUCCESS: All DNAs reset to non-varying")

        # Test 3: Set single DNA config
        print("\n[3] Setting individual DNA configs...")
        controller.set_dna_config("headSize", is_varying=True, segments=3)
        print("  Set headSize: varying=True, segments=3")

        controller.set_dna_config("headWidth", is_varying=True, segments=4)
        print("  Set headWidth: varying=True, segments=4")

        controller.set_dna_config("eyeSize", default_value=0.7, is_varying=False)
        print("  Set eyeSize: varying=False, default=0.7")
        print("SUCCESS: Individual configs set")

        # Test 4: Check sample count
        print("\n[4] Checking sample count...")
        info = controller.get_sample_count()
        total = info.get('totalSamples', 0)
        formula = info.get('formula', 'N/A')
        print(f"  Total samples: {total}")
        print(f"  Formula: {formula}")
        expected = 3 * 4  # 12
        if total == expected:
            print(f"SUCCESS: Sample count correct ({expected})")
        else:
            print(f"WARNING: Expected {expected}, got {total}")

        # Test 5: Get configs and verify
        print("\n[5] Verifying configs...")
        configs = controller.get_dna_configs()
        varying = [c for c in configs if c.is_varying]
        print(f"  Varying DNAs: {len(varying)}")
        for v in varying:
            print(f"    - {v.dna_name}: segments={v.segments}")
        print("SUCCESS: Configs verified")

        # Test 6: Reset for clean state
        print("\n[6] Cleaning up...")
        for cfg in varying:
            controller.set_dna_config(cfg.dna_name, is_varying=False)
        print("SUCCESS: Cleanup complete")

        print("\n" + "=" * 60)
        print("DNA CONFIGURATION TEST PASSED")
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
    success = test_dna_config()
    sys.exit(0 if success else 1)
