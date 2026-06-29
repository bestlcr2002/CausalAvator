# CausalAvatar — UMA Point Cloud Dataset Generator

A Unity-based system for generating 3D point cloud datasets of human avatars with configurable causal structure between morphological parameters (DNA). Designed for research in causal representation learning, 3D shape analysis, and out-of-distribution generalization.

---

## Overview

The system renders UMA (Universal Model Avatar) characters into colored point clouds (`.ply`) while systematically varying their DNA parameters — morphological sliders controlling face shape, body proportions, and more. Two generation paradigms are supported:

| Mode | Description |
|------|-------------|
| **Cartesian (deterministic)** | Full grid over selected DNAs — no randomness, reproducible by design |
| **Causal (random)** | Random samples where dependent DNAs follow user-defined functional relationships |

Both modes can optionally export baked FBX meshes alongside each point cloud, and the Cartesian mode supports disjoint train/val/test splits whose DNA values are strictly out-of-distribution relative to the training grid.

---

## Repository Layout

```
causalavator/
├── causalavator/              # Built Unity application (Windows)
│   ├── UMAdataset.exe         # Launch this to run the generator
│   └── UMAdataset_Data/       # Unity runtime data
│       └── StreamingAssets/
│           └── dna_region_influence_map.json   # Per-DNA region weights
└── pythoncontrol/             # Python client for TCP automation
    ├── cartesian_controller.py     # Controller class
    ├── test_01_connection.py
    ├── test_02_dna_config.py
    ├── test_03_relationships.py
    ├── test_04_generate_3x3.py
    ├── test_05_generate_causal.py
    ├── test_06_fbx_export.py
    ├── test_disjoint_split.py
    └── run_all_tests.py
```

The Unity source project lives separately at `C:/unityproject/UMAdataset/`.

---

## DNA Parameters

All DNA values are normalized to **[0, 1]**. There are 51 named parameters split into three categories:

| Category | Count | Examples |
|----------|-------|---------|
| Face | 29 | headSize, headWidth, eyeSize, noseSize, chinSize, earsSize … |
| Body | 19 | height, bodyFitness, armLength, legsSize, neckThickness … |
| Excluded | 3 | skinRedness, skinGreenness, skinBlueness (color — always fixed) |

**Face DNAs (29):** headSize, headWidth, foreheadSize, foreheadPosition, eyeSize, eyeSpacing, eyeRotation, noseSize, noseWidth, nosePronounced, noseInclination, nosePosition, noseFlatten, noseCurve, mouthSize, lipsSize, cheekSize, cheekPosition, lowCheekPosition, lowCheekPronounced, jawsSize, jawsPosition, chinSize, chinPosition, chinPronounced, mandibleSize, earsSize, earsPosition, earsRotation

**Body DNAs (19):** height, bodyFitness, belly, waist, breastSize, gluteusSize, upperWeight, lowerWeight, upperMuscle, lowerMuscle, armLength, armWidth, forearmLength, forearmWidth, handsSize, legsSize, legSeparation, feetSize, neckThickness

---

## Generation Modes

### Cartesian Mode (recommended for causal datasets)

Generates a **deterministic Cartesian product** of uniform grids over selected DNA parameters. No randomness — every combination of grid values is enumerated exactly once.

**Child node formula:** `Z_c = α × g(Z_PA) + (1−α) × U_c`

Where:
- `Z_PA` = parent DNA value (from grid)
- `U_c` = child's own grid value
- `α` = blend factor (0 = independent, 1 = fully determined by parent)
- `g(·)` = bounded causal function mapping [0,1] → [0,1]

Example: 3 DNAs each with 4 segments → 4³ = 64 samples.

#### Bounded Causal Function Types

All functions strictly map [0,1] → [0,1] without clamping.

| Type | Formula | Parameters |
|------|---------|-----------|
| Linear | g(x) = ax + b | a ∈ [−b, 1−b], b ∈ [0,1] |
| Square | g(x) = x² | — |
| SquareRoot | g(x) = √x | — |
| Power | g(x) = xⁿ | n > 0 |
| Average | g(x₁,…,xₙ) = Σxᵢ/n | multi-parent |
| WeightedAverage | g(x₁,…,xₙ) = Σ(wᵢxᵢ)/Σwᵢ | weights wᵢ > 0 |
| Product | g(x₁,…,xₙ) = ∏xᵢ | multi-parent |
| GeometricMean | g(x₁,…,xₙ) = (∏xᵢ)^(1/n) | multi-parent |

Special linear cases: Equal (a=1, b=0) → g(x)=x; Minus (a=−1, b=1) → g(x)=1−x.

### Causal Mode (Editor only)

Available inside the Unity Editor via **Tools → UMA Causal Dataset Generator**. Generates random samples where dependent (target) DNAs follow causal functions of independent (source) DNAs. Supports optional additive noise ±0.1.

### Basic Random Mode (Editor only)

Available via **Tools → UMA Dataset Generator**. Generates samples by randomizing selected DNA parameters independently (no causal structure).

---

## Point Cloud Export Modes

| Mode | Description |
|------|-------------|
| Uniform | Area-weighted sampling over the entire mesh |
| YStratified | Uniform height-stratified sampling (equal density top to bottom) |
| HeadOnly | Samples only from the head region |
| HeadFocused | 90% head region + 10% body |

Points are exported in **ASCII PLY** format with `x y z red green blue` per vertex. Color is sampled from the character's texture via barycentric UV interpolation with alpha cutoff to discard transparent regions (hair edges, eyebrows).

---

## FBX Export

When enabled, each sample produces a `.fbx` baked static mesh file alongside the `.ply` point cloud:
- Same filename prefix: `sample_000000.ply` + `sample_000000.fbx`
- FBX contains the baked geometry with normals and UVs
- Compatible with Blender, Maya, and other 3D tools

---

## Disjoint Train/Val/Test Split

When enabled, generation produces three independent sets:

```
<output>/
├── metadata.json        — training samples (Cartesian grid)
├── val/
│   └── metadata.json    — validation samples
├── test/
│   └── metadata.json    — test samples
└── split_info.json      — counts summary
```

- **Training**: full Cartesian grid
- **Val / Test**: random samples drawn from DNA values that fall **between** grid points — strictly out-of-distribution for all varying dimensions
- Default ratio: 5:1:1 (train:val:test)
- Configurable seed for reproducibility

---

## Output Format

Each dataset folder contains:

```
<DatasetName>_<timestamp>/
├── metadata.json            # All samples: sampleIndex + dnaValues dict
├── dataset_info.txt         # Generation parameters summary
├── causal_matrix.txt        # Causal relationships (if any)
├── sample_000000.ply        # Point cloud (ASCII PLY, XYZ + RGB)
├── sample_000000_dna.txt    # Per-sample DNA values (text)
├── sample_000000.fbx        # Baked mesh (if FBX export enabled)
├── val/                     # Validation set (if disjoint split enabled)
└── test/                    # Test set (if disjoint split enabled)
```

Both `sampleIndex` and all 51 DNA values are recorded per sample. The fixed RNG seed (42) ensures reproducible point cloud sampling.

---

## TCP Automation (Python Interface)

The Unity application exposes a **TCP server on port 9999** that accepts JSON commands. The Python controller (`pythoncontrol/cartesian_controller.py`) wraps this protocol into a clean API.

### Prerequisites

1. Launch `causalavator/UMAdataset.exe`
2. Press Play (or wait for auto-start)
3. Click **"Cartesian Mode"** in the UI to activate the Cartesian generator

### Quick Start

```python
from cartesian_controller import CartesianController, ExportMode

controller = CartesianController()   # default: localhost:9999
controller.connect()

# Configure DNA grid
controller.set_dna_config("headSize",  is_varying=True, segments=3)
controller.set_dna_config("headWidth", is_varying=True, segments=3)

# Optional: causal relationship
controller.add_equal_relationship("headSize", "foreheadSize")
controller.set_child_alpha("foreheadSize", alpha=0.8)

# Check grid size (3 × 3 = 9)
info = controller.get_sample_count()
print(f"Samples: {info['totalSamples']}")

# Configure export
controller.set_export_settings(
    dataset_name="my_dataset",
    points_per_sample=2048,
    export_mode=ExportMode.UNIFORM
)

# Generate and wait
result = controller.generate(wait_for_completion=True)
print(f"Done: {result.samples_generated} samples → {result.output_path}")

controller.disconnect()
```

### Key API Methods

| Method | Description |
|--------|-------------|
| `connect()` / `disconnect()` | Open/close TCP connection |
| `set_dna_config(name, is_varying, segments, default_value)` | Configure one DNA |
| `reset_all_dnas()` | Reset all DNAs to non-varying at 0.5 |
| `add_equal_relationship(src, tgt)` | Add `tgt = src` relationship |
| `add_minus_relationship(src, tgt)` | Add `tgt = 1 − src` relationship |
| `add_square_relationship(src, tgt)` | Add `tgt = src²` relationship |
| `add_relationship(src, tgt, function_type, param_a, param_b)` | General relationship |
| `set_child_alpha(dna, alpha)` | Set α blend factor for a child node |
| `clear_relationships()` | Remove all causal relationships |
| `set_export_settings(...)` | Configure dataset name, points, mode, FBX, split |
| `enable_fbx_export(True)` | Enable FBX mesh export |
| `enable_disjoint_split(True, ratio_train, ratio_val, ratio_test, random_seed)` | Enable split |
| `generate(wait_for_completion, progress_callback, timeout)` | Start generation |
| `get_sample_count()` | Returns `{totalSamples, formula, varyingDNAs}` |
| `get_status()` | Returns `{isGenerating, currentSample, …}` |
| `cancel()` | Abort current generation |

### Running the Tests

```bash
# Full numbered test suite (tests 01–06), requires Unity running
python run_all_tests.py

# Individual tests
python test_01_connection.py        # connectivity
python test_02_dna_config.py        # DNA configuration
python test_03_relationships.py     # causal relationships
python test_04_generate_3x3.py      # 3×3 = 9 sample Cartesian generation
python test_05_generate_causal.py   # 3×2 = 6 sample causal generation
python test_06_fbx_export.py        # 2×2 = 4 sample FBX export

# Standalone disjoint split test (10×10 grid, 5:1:1 ratio)
python test_disjoint_split.py
```

---

## Unity Source Project

The Unity source is at `C:/unityproject/UMAdataset/`. Key scripts:

### Editor Tools (`Assets/Editor/`)

| Script | Menu | Description |
|--------|------|-------------|
| `UMADatasetGenerator.cs` | Tools → UMA Dataset Generator | Basic random generation (single or multi-parameter) |
| `UMACausalDatasetGenerator.cs` | Tools → UMA Causal Dataset Generator | Causal structure generation with noise support |

### Runtime Components (`Assets/UMAtoUser/`)

| Script | Description |
|--------|-------------|
| `CartesianDatasetGenerator.cs` | Core MonoBehaviour — Cartesian product generation |
| `CartesianDatasetGUI.cs` | In-game overlay GUI for manual control |
| `CartesianAutomationController.cs` | TCP command bridge (connects Python to generator) |
| `CartesianDNAConfig.cs` | DNA config + grid value computation |
| `BoundedCausalFunctions.cs` | All bounded function implementations + validation |
| `RuntimeCausalDatasetGenerator.cs` | Runtime causal dataset generator |
| `RuntimeDatasetUI.cs` / `RuntimeDatasetGUI.cs` | Runtime UI controllers |
| `RuntimeFBXExporter.cs` | FBX baking and export |
| `RuntimePointCloudExporter.cs` | PLY point cloud sampling |
| `DNACategories.cs` | DNA category map (Face / Body / Excluded) |
| `DatasetExportSettings.cs` | ScriptableObject for reusable export configs |

### TCP Layer (`Assets/UMAtoUser/TCP/`)

| Script | Description |
|--------|-------------|
| `AutomationServer.cs` | TCP listener on port 9999 (background thread) |
| `AutomationController.cs` | General command dispatcher |
| `AutomationProtocol.cs` | Message format definitions |

### Editor Workflow

1. Open `Assets/Scenes/SampleScene.unity`
2. Drag the UMA avatar from the Hierarchy into the **Avatar** field
3. Click **Load DNA Parameters** to populate the DNA list
4. Define causal relationships and configure generation settings
5. Click **Generate** — output goes to `Assets/database/<DatasetName>_<timestamp>/`

---

## Constant DNA Control

When using the Causal Generator (Editor mode), DNAs not involved in any causal relationship can be **locked to a constant value** instead of being randomized:

- **Lock All Non-Causal** — pins all free parameters to a chosen default (0.0–1.0)
- Individual parameters can be toggled and set via slider
- Target DNAs (driven by a relationship) cannot be locked
- Constants are applied last, overriding any causal computation

This is useful for isolating the effect of specific parameters while holding everything else fixed.

---

## Requirements

- **Runtime**: Windows 64-bit (the built `.exe` is Windows only)
- **Python**: 3.8+ (standard library only — no extra packages needed)
- **Unity source** (for modification): Unity 2022+ with UMA package installed

---

## Default Paths

| Path | Purpose |
|------|---------|
| `Assets/database/` | Default output for Editor-mode generators |
| `C:/unityproject/training/` | Default output for runtime / Python-driven generation |
| Port `9999` | TCP automation server |
| RNG seed `42` | Fixed seed for both DNA value generation and point cloud sampling |
