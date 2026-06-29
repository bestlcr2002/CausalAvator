#!/usr/bin/env python
"""
Test script for disjoint train/val/test split functionality.

Tests:
- 10x10 grid = 100 training samples
- 5:1:1 ratio → 20 val, 20 test samples
- Verifies DNA values are disjoint between sets
"""

import os
import sys
import json
import time

from cartesian_controller import CartesianController, ExportMode

# Configuration
HOST = 'localhost'
PORT = 9999
OUTPUT_DIR = 'C:/unityproject/training/test_disjoint_split'

# Test parameters
FACTORS = ['noseSize', 'mouthSize']  # 2 factors for 10x10 grid
SEGMENTS = 10  # 10x10 = 100 training samples
POINTS_PER_SAMPLE = 5000  # Fewer points for faster testing
SPLIT_RATIO = (5, 1, 1)  # 5:1:1 → 100:20:20


def main():
    print("=" * 60)
    print("TEST: Disjoint Train/Val/Test Split")
    print("=" * 60)
    print(f"Factors: {FACTORS}")
    print(f"Grid: {SEGMENTS}x{SEGMENTS} = {SEGMENTS**len(FACTORS)} training samples")
    print(f"Split ratio: {SPLIT_RATIO[0]}:{SPLIT_RATIO[1]}:{SPLIT_RATIO[2]}")

    expected_train = SEGMENTS ** len(FACTORS)
    expected_val = round(expected_train / SPLIT_RATIO[0] * SPLIT_RATIO[1])
    expected_test = round(expected_train / SPLIT_RATIO[0] * SPLIT_RATIO[2])
    print(f"Expected: Train={expected_train}, Val={expected_val}, Test={expected_test}")
    print()

    # Connect to Unity
    print("Connecting to Unity...")
    controller = CartesianController(host=HOST, port=PORT)

    if not controller.connect(timeout=15.0):
        print("ERROR: Failed to connect to Unity!")
        print("Make sure the Unity application is running.")
        return False

    print("[OK] Connected to Unity")
    print()

    try:
        # Reset all DNAs to default
        print("Resetting DNA parameters...")
        controller.reset_all_dnas()

        # Configure varying DNAs
        print(f"Configuring {len(FACTORS)} varying factors...")
        for factor in FACTORS:
            result = controller.set_dna_config(
                dna_name=factor,
                is_varying=True,
                segments=SEGMENTS
            )
            print(f"  [OK] {factor}: varying=True, segments={SEGMENTS}")

        # Verify sample count
        sample_info = controller.get_sample_count()
        sample_count = sample_info.get('totalSamples', 0) if isinstance(sample_info, dict) else sample_info
        print(f"\nSample count: {sample_count}")
        assert sample_count == expected_train, f"Expected {expected_train}, got {sample_count}"

        # Enable disjoint split
        print("\nEnabling disjoint split...")
        split_result = controller.enable_disjoint_split(
            enable=True,
            ratio_train=SPLIT_RATIO[0],
            ratio_val=SPLIT_RATIO[1],
            ratio_test=SPLIT_RATIO[2],
            random_seed=42
        )
        print(f"  enableDisjointSplit: {split_result.get('enableDisjointSplit')}")
        print(f"  splitRatioTrain: {split_result.get('splitRatioTrain')}")
        print(f"  splitRatioVal: {split_result.get('splitRatioVal')}")
        print(f"  splitRatioTest: {split_result.get('splitRatioTest')}")

        # Set export settings
        print("\nSetting export settings...")
        controller.set_export_settings(
            dataset_name="disjoint_test_10x10",
            output_path=OUTPUT_DIR,
            points_per_sample=POINTS_PER_SAMPLE,
            export_mode=ExportMode.HEAD_ONLY
        )

        # Progress callback
        def on_progress(info):
            print(f"  Progress: {info.current}/{info.total} ({info.percent:.1f}%) - {info.message}")

        # Generate dataset
        print("\n" + "=" * 60)
        print("GENERATING DATASET...")
        print("=" * 60)

        start_time = time.time()
        result = controller.generate(
            wait_for_completion=True,
            progress_callback=on_progress,
            timeout=600
        )
        elapsed = time.time() - start_time

        print("\n" + "=" * 60)
        print("GENERATION COMPLETE")
        print("=" * 60)
        print(f"Success: {result.success}")
        print(f"Output path: {result.output_path}")
        print(f"Samples generated: {result.samples_generated}")
        print(f"Time: {elapsed:.1f}s")

        if not result.success:
            print(f"ERROR: {result.error_message}")
            return False

        # Verify output
        print("\n" + "=" * 60)
        print("VERIFYING OUTPUT...")
        print("=" * 60)

        output_path = result.output_path

        # Check split_info.json
        split_info_path = os.path.join(output_path, "split_info.json")
        if os.path.exists(split_info_path):
            with open(split_info_path, 'r') as f:
                split_info = json.load(f)
            print(f"\nSplit info:")
            print(f"  Train count: {split_info.get('trainCount')}")
            print(f"  Val count: {split_info.get('valCount')}")
            print(f"  Test count: {split_info.get('testCount')}")
            print(f"  Total count: {split_info.get('totalCount')}")
        else:
            print("WARNING: split_info.json not found")

        # Check training metadata
        train_meta_path = os.path.join(output_path, "metadata.json")
        if os.path.exists(train_meta_path):
            with open(train_meta_path, 'r') as f:
                train_meta = json.load(f)
            print(f"\nTraining samples: {len(train_meta)}")
        else:
            print("WARNING: Training metadata.json not found")
            train_meta = []

        # Check val metadata
        val_meta_path = os.path.join(output_path, "val", "metadata.json")
        if os.path.exists(val_meta_path):
            with open(val_meta_path, 'r') as f:
                val_meta = json.load(f)
            print(f"Validation samples: {len(val_meta)}")
        else:
            print("WARNING: Val metadata.json not found")
            val_meta = []

        # Check test metadata
        test_meta_path = os.path.join(output_path, "test", "metadata.json")
        if os.path.exists(test_meta_path):
            with open(test_meta_path, 'r') as f:
                test_meta = json.load(f)
            print(f"Test samples: {len(test_meta)}")
        else:
            print("WARNING: Test metadata.json not found")
            test_meta = []

        # Verify disjoint DNA values
        print("\n" + "-" * 40)
        print("Verifying disjoint DNA values...")
        print("-" * 40)

        # Extract DNA values from each set
        def extract_dna_values(metadata, factors):
            """Extract unique DNA values for each factor."""
            values = {f: set() for f in factors}
            for sample in metadata:
                dna_values = sample.get('dnaValues', {})
                for f in factors:
                    if f in dna_values:
                        values[f].add(round(dna_values[f], 6))
            return values

        train_values = extract_dna_values(train_meta, FACTORS)
        val_values = extract_dna_values(val_meta, FACTORS)
        test_values = extract_dna_values(test_meta, FACTORS)

        print(f"\nTraining grid values:")
        for f in FACTORS:
            sorted_vals = sorted(train_values[f])
            print(f"  {f}: {sorted_vals[:5]}... ({len(sorted_vals)} values)")

        print(f"\nValidation values (should NOT overlap with training):")
        for f in FACTORS:
            sorted_vals = sorted(val_values[f])
            overlap = train_values[f] & val_values[f]
            status = "PASS" if len(overlap) == 0 else f"FAIL (overlap: {overlap})"
            print(f"  {f}: {sorted_vals[:5]}... ({len(sorted_vals)} values) - {status}")

        print(f"\nTest values (should NOT overlap with training or val):")
        for f in FACTORS:
            sorted_vals = sorted(test_values[f])
            overlap_train = train_values[f] & test_values[f]
            overlap_val = val_values[f] & test_values[f]
            status_train = "PASS" if len(overlap_train) == 0 else f"FAIL (overlap with train: {overlap_train})"
            status_val = "PASS" if len(overlap_val) == 0 else f"FAIL (overlap with val: {overlap_val})"
            print(f"  {f}: {sorted_vals[:5]}... ({len(sorted_vals)} values)")
            print(f"      vs train: {status_train}")
            print(f"      vs val: {status_val}")

        # Final verification
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)

        all_pass = True

        # Check counts
        if len(train_meta) == expected_train:
            print(f"[PASS] Training count: {len(train_meta)} == {expected_train}")
        else:
            print(f"[FAIL] Training count: {len(train_meta)} != {expected_train}")
            all_pass = False

        if len(val_meta) == expected_val:
            print(f"[PASS] Validation count: {len(val_meta)} == {expected_val}")
        else:
            print(f"[FAIL] Validation count: {len(val_meta)} != {expected_val}")
            all_pass = False

        if len(test_meta) == expected_test:
            print(f"[PASS] Test count: {len(test_meta)} == {expected_test}")
        else:
            print(f"[FAIL] Test count: {len(test_meta)} != {expected_test}")
            all_pass = False

        # Check disjoint
        for f in FACTORS:
            if len(train_values[f] & val_values[f]) == 0:
                print(f"[PASS] {f}: Train-Val disjoint")
            else:
                print(f"[FAIL] {f}: Train-Val overlap")
                all_pass = False

            if len(train_values[f] & test_values[f]) == 0:
                print(f"[PASS] {f}: Train-Test disjoint")
            else:
                print(f"[FAIL] {f}: Train-Test overlap")
                all_pass = False

            if len(val_values[f] & test_values[f]) == 0:
                print(f"[PASS] {f}: Val-Test disjoint")
            else:
                print(f"[FAIL] {f}: Val-Test overlap")
                all_pass = False

        print("\n" + "=" * 60)
        if all_pass:
            print("ALL TESTS PASSED!")
        else:
            print("SOME TESTS FAILED!")
        print("=" * 60)

        return all_pass

    finally:
        controller.disconnect()
        print("\n[OK] Disconnected from Unity")


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
