"""
Run All Cartesian Controller Tests

Runs all test files in sequence:
1. Connection test
2. DNA configuration test
3. Relationships test
4. 3x3 pure Cartesian generation
5. 3x2 causal dataset generation
6. FBX mesh export

Prerequisites: Unity running in Play mode with Cartesian mode active.
"""

import sys
import subprocess
import time


def run_test(test_file: str, test_name: str) -> bool:
    """Run a single test file."""
    print("\n" + "=" * 70)
    print(f"RUNNING: {test_name}")
    print("=" * 70)

    result = subprocess.run(
        [sys.executable, test_file],
        capture_output=False
    )

    return result.returncode == 0


def main():
    print("=" * 70)
    print("CARTESIAN CONTROLLER - FULL TEST SUITE")
    print("=" * 70)
    print("\nPrerequisites:")
    print("  1. Unity must be running in Play mode")
    print("  2. Cartesian mode must be active in the UI")
    print("\nTests to run:")
    print("  1. Connection test")
    print("  2. DNA configuration test")
    print("  3. Relationships test")
    print("  4. 3x3 pure Cartesian generation")
    print("  5. 3x2 causal dataset generation")
    print("  6. FBX mesh export")

    input("\nPress Enter to start tests...")

    tests = [
        ("test_01_connection.py", "Test 01: Connection"),
        ("test_02_dna_config.py", "Test 02: DNA Configuration"),
        ("test_03_relationships.py", "Test 03: Relationships"),
        ("test_04_generate_3x3.py", "Test 04: Generate 3x3 Pure Cartesian"),
        ("test_05_generate_causal.py", "Test 05: Generate 3x2 Causal"),
        ("test_06_fbx_export.py", "Test 06: FBX Mesh Export"),
    ]

    results = []
    start_time = time.time()

    for test_file, test_name in tests:
        success = run_test(test_file, test_name)
        results.append((test_name, success))

        if not success:
            print(f"\n*** {test_name} FAILED ***")
            response = input("Continue with remaining tests? (y/n): ")
            if response.lower() != 'y':
                break

    total_time = time.time() - start_time

    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, s in results if s)
    failed = sum(1 for _, s in results if not s)

    for name, success in results:
        status = "PASSED" if success else "FAILED"
        print(f"  {name}: {status}")

    print("-" * 70)
    print(f"Total: {passed} passed, {failed} failed")
    print(f"Time: {total_time:.1f} seconds")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
