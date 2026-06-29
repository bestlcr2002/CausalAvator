# Cartesian Dataset Generator - Python Controller

Standalone Python interface for UMA Cartesian Dataset Generator.

## Features

- **Deterministic Cartesian Product Generation**: No randomness, all DNA values from uniform grids
- **Bounded Causal Functions**: All functions map [0,1] → [0,1] strictly
- **Child Node Formula**: `Z_c = α × g(Z_PA) + (1-α) × U_c`
- **FBX Export**: Optional baked mesh export alongside each PLY point cloud
- **Disjoint Split**: Automatic train/val/test split with non-overlapping DNA values
- **TCP Communication**: Controls Unity via TCP socket

## Files

| File | Description |
|------|-------------|
| `cartesian_controller.py` | Main controller class |
| `test_01_connection.py` | Test connection to Unity |
| `test_02_dna_config.py` | Test DNA configuration |
| `test_03_relationships.py` | Test causal relationships |
| `test_04_generate_3x3.py` | Generate 3×3 pure Cartesian dataset |
| `test_05_generate_causal.py` | Generate 3×2 causal dataset |
| `test_06_fbx_export.py` | Test FBX mesh export alongside PLY |
| `test_disjoint_split.py` | Test disjoint train/val/test split generation |
| `run_all_tests.py` | Run tests 01–06 in sequence |

## Prerequisites

1. Unity running in Play mode
2. Cartesian mode active in the UI (click "Cartesian Mode" button)

## Quick Start

```python
from cartesian_controller import CartesianController, ExportMode

# Connect
controller = CartesianController()
controller.connect()

# Configure DNAs
controller.set_dna_config("headSize", is_varying=True, segments=3)
controller.set_dna_config("headWidth", is_varying=True, segments=3)

# Check sample count (3 × 3 = 9)
info = controller.get_sample_count()
print(f"Total samples: {info['totalSamples']}")

# Configure export
controller.set_export_settings(
    dataset_name="my_dataset",
    points_per_sample=2048,
    export_mode=ExportMode.UNIFORM
)

# Generate
result = controller.generate(wait_for_completion=True)
print(f"Generated {result.samples_generated} samples")

# Disconnect
controller.disconnect()
```

## Causal Relationships

```python
# Add relationship: target = source (Equal)
controller.add_equal_relationship("headSize", "foreheadSize")

# Add relationship: target = 1 - source (Minus)
controller.add_minus_relationship("headSize", "chinSize")

# Add relationship: target = source^2 (Square)
controller.add_square_relationship("headSize", "eyeSize")

# Set child alpha (blend factor)
controller.set_child_alpha("foreheadSize", alpha=0.8)
# Result: foreheadSize = 0.8 * headSize + 0.2 * uniform_grid_value
```

## Bounded Function Types

| Type | Formula | Use Case |
|------|---------|----------|
| Linear | g(x) = ax + b | General scaling |
| Square | g(x) = x² | Accelerating growth |
| SquareRoot | g(x) = √x | Decelerating growth |
| Power | g(x) = x^n | Custom curve |
| Average | g(x₁,...,xₙ) = Σxᵢ/n | Multi-parent mean |
| WeightedAverage | g(x₁,...,xₙ) = Σ(wᵢxᵢ)/Σwᵢ | Weighted multi-parent |
| Product | g(x₁,...,xₙ) = ∏xᵢ | Multiplicative interaction |
| GeometricMean | g(x₁,...,xₙ) = (∏xᵢ)^(1/n) | Geometric multi-parent |

## Linear Parameter Constraints

For `g(x) = ax + b` to map [0,1] → [0,1]:
- `b ∈ [0, 1]`
- `a ∈ [-b, 1-b]`

Special cases:
- Equal: a=1, b=0 → g(x) = x
- Minus: a=-1, b=1 → g(x) = 1-x

## FBX Export

Export a baked static FBX mesh alongside each PLY point cloud:

```python
# Enable FBX export
controller.enable_fbx_export(True)

# Or via set_export_settings
controller.set_export_settings(
    dataset_name="my_dataset",
    points_per_sample=2048,
    export_mode=ExportMode.UNIFORM,
    export_fbx=True
)

result = controller.generate(wait_for_completion=True)
# Each sample produces: sample_000000.ply + sample_000000.fbx
```

Each FBX file contains the baked static geometry with normals and UVs.

## Disjoint Train/Val/Test Split

Generate validation and test sets whose DNA values do not appear in the training grid:

```python
# Enable 5:1:1 split (default)
controller.enable_disjoint_split(True)

# Custom 8:1:1 split with fixed seed
controller.enable_disjoint_split(
    enable=True,
    ratio_train=8,
    ratio_val=1,
    ratio_test=1,
    random_seed=42
)

result = controller.generate(wait_for_completion=True)
# Output layout:
#   <output>/metadata.json        — training samples
#   <output>/val/metadata.json    — validation samples
#   <output>/test/metadata.json   — test samples
#   <output>/split_info.json      — split counts summary

# Disable
controller.enable_disjoint_split(False)
```

The training set uses the Cartesian grid. Validation and test samples are drawn from DNA values that fall between grid points (strictly out-of-distribution for the training distribution).

## Running Tests

```bash
# Run all numbered tests (01–06)
python run_all_tests.py

# Run individual tests
python test_01_connection.py
python test_02_dna_config.py
python test_03_relationships.py
python test_04_generate_3x3.py
python test_05_generate_causal.py
python test_06_fbx_export.py

# Standalone disjoint split test (10x10 grid, 5:1:1 ratio)
python test_disjoint_split.py
```

## DNA Categories

- **Face DNAs (29)**: headSize, headWidth, foreheadSize, foreheadPosition, eyeSize, eyeSpacing, eyeRotation, noseSize, noseWidth, nosePronounced, noseInclination, nosePosition, noseFlatten, noseCurve, mouthSize, lipsSize, cheekSize, cheekPosition, lowCheekPosition, lowCheekPronounced, jawsSize, jawsPosition, chinSize, chinPosition, chinPronounced, mandibleSize, earsSize, earsPosition, earsRotation
- **Body DNAs (19)**: height, bodyFitness, belly, waist, breastSize, gluteusSize, upperWeight, lowerWeight, upperMuscle, lowerMuscle, armLength, armWidth, forearmLength, forearmWidth, handsSize, legsSize, legSeparation, feetSize, neckThickness
- **Excluded (3)**: skinRedness, skinGreenness, skinBlueness (color DNAs, not used as causal factors)
