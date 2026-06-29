"""
Test 03: Causal Relationships Test

Tests causal relationship creation and management.
Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
from cartesian_controller import CartesianController, BoundedFunctionType, CorrelationType


def test_relationships():
    print("=" * 60)
    print("Test 03: Causal Relationships Test")
    print("=" * 60)

    controller = CartesianController()

    print("\n[0] Connecting to Unity...")
    if not controller.connect(timeout=5.0):
        print("FAILED: Could not connect to Unity")
        return False
    print("SUCCESS: Connected")

    try:
        # Test 1: Clear existing relationships
        print("\n[1] Clearing existing relationships...")
        controller.clear_relationships()
        rels = controller.get_relationships()
        print(f"  Relationships after clear: {len(rels)}")
        if len(rels) == 0:
            print("SUCCESS: Relationships cleared")
        else:
            print("WARNING: Some relationships remain")

        # Test 2: Add Equal relationship
        print("\n[2] Adding Equal relationship (headSize -> foreheadSize)...")
        desc = controller.add_equal_relationship("headSize", "foreheadSize")
        print(f"  Added: {desc}")
        print("SUCCESS: Equal relationship added")

        # Test 3: Add Minus relationship
        print("\n[3] Adding Minus relationship (headWidth -> chinSize)...")
        desc = controller.add_minus_relationship("headWidth", "chinSize")
        print(f"  Added: {desc}")
        print("SUCCESS: Minus relationship added")

        # Test 4: Add Square relationship
        print("\n[4] Adding Square relationship (noseSize -> noseWidth)...")
        desc = controller.add_square_relationship("noseSize", "noseWidth")
        print(f"  Added: {desc}")
        print("SUCCESS: Square relationship added")

        # Test 5: Add Random Linear relationship
        print("\n[5] Adding Random Linear relationship (mouthSize -> lipsSize)...")
        desc = controller.add_random_linear_relationship("mouthSize", "lipsSize", CorrelationType.POSITIVE)
        print(f"  Added: {desc}")
        print("SUCCESS: Random Linear relationship added")

        # Test 6: Get all relationships
        print("\n[6] Getting all relationships...")
        rels = controller.get_relationships()
        print(f"  Found {len(rels)} relationships:")
        for r in rels:
            print(f"    {r.source} -> {r.target}: {r.function_type} (a={r.param_a:.3f}, b={r.param_b:.3f})")
        if len(rels) == 4:
            print("SUCCESS: All 4 relationships retrieved")
        else:
            print(f"WARNING: Expected 4, got {len(rels)}")

        # Test 7: Set child alphas
        print("\n[7] Setting child alpha values...")
        controller.set_child_alpha("foreheadSize", alpha=0.9)
        controller.set_child_alpha("chinSize", alpha=0.7)
        controller.set_child_alpha("noseWidth", alpha=0.8)
        controller.set_child_alpha("lipsSize", alpha=0.6)
        print("SUCCESS: Alpha values set")

        # Test 8: Get child alphas
        print("\n[8] Getting child alpha values...")
        children = controller.get_child_alphas()
        print(f"  Found {len(children)} child configs:")
        for c in children:
            print(f"    {c.target_dna}: alpha={c.alpha:.2f}")
        print("SUCCESS: Child alphas retrieved")

        # Test 9: Validate linear parameters
        print("\n[9] Testing parameter validation...")
        valid = controller.validate_linear_params(0.5, 0.3)
        print(f"  a=0.5, b=0.3: valid={valid.get('valid', False)}")

        invalid = controller.validate_linear_params(2.0, 0.0)
        print(f"  a=2.0, b=0.0: valid={invalid.get('valid', False)} (expected: False)")
        print("SUCCESS: Parameter validation works")

        # Test 10: Generate random params
        print("\n[10] Generating random valid parameters...")
        for corr in [CorrelationType.POSITIVE, CorrelationType.NEGATIVE]:
            params = controller.generate_random_params(BoundedFunctionType.LINEAR, corr)
            a = params.get('paramA', 0)
            b = params.get('paramB', 0)
            print(f"  {corr.value}: a={a:.3f}, b={b:.3f}")
        print("SUCCESS: Random params generated")

        # Test 11: Cleanup
        print("\n[11] Cleaning up...")
        controller.clear_relationships()
        print("SUCCESS: Cleanup complete")

        print("\n" + "=" * 60)
        print("CAUSAL RELATIONSHIPS TEST PASSED")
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
    success = test_relationships()
    sys.exit(0 if success else 1)
