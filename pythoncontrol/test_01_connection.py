"""
Test 01: Connection Test

Tests basic connection to Unity and retrieves status.
Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
from cartesian_controller import CartesianController


def test_connection():
    print("=" * 60)
    print("Test 01: Connection Test")
    print("=" * 60)

    controller = CartesianController()

    # Test 1: Connect
    print("\n[1] Connecting to Unity...")
    if not controller.connect(timeout=5.0):
        print("FAILED: Could not connect to Unity")
        print("Make sure Unity is running in Play mode with Cartesian mode active.")
        return False
    print("SUCCESS: Connected to Unity")

    try:
        # Test 2: Get DNA list
        print("\n[2] Getting DNA list...")
        dnas = controller.get_dna_list()
        print(f"SUCCESS: Found {len(dnas)} DNA parameters")
        print(f"  First 5: {dnas[:5]}")

        # Test 3: Get status
        print("\n[3] Getting status...")
        status = controller.get_status()
        print(f"SUCCESS: Status retrieved")
        print(f"  isGenerating: {status.get('isGenerating', False)}")
        print(f"  varyingDNACount: {status.get('varyingDNACount', 0)}")
        print(f"  relationshipCount: {status.get('relationshipCount', 0)}")

        # Test 4: Get sample count
        print("\n[4] Getting sample count...")
        info = controller.get_sample_count()
        print(f"SUCCESS: Sample count retrieved")
        print(f"  totalSamples: {info.get('totalSamples', 0)}")

        print("\n" + "=" * 60)
        print("CONNECTION TEST PASSED")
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
    success = test_connection()
    sys.exit(0 if success else 1)
