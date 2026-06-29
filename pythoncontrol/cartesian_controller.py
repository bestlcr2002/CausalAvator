"""
Cartesian Dataset Generator Controller

Standalone Python interface for UMA Cartesian Dataset Generator.
Features:
- Deterministic uniform Cartesian product generation (no randomness)
- DNA configuration with varying/fixed states
- Bounded causal relationships [0,1] -> [0,1]
- Child node formula: Z_c = alpha * g(Z_PA) + (1 - alpha) * U_c
"""

import socket
import json
import time
import threading
import uuid
from typing import Optional, Dict, List, Callable, Union
from dataclasses import dataclass
from enum import Enum
from queue import Queue, Empty


# ==================== Enums ====================

class BoundedFunctionType(Enum):
    """Types of bounded causal functions. All map [0,1] -> [0,1] strictly."""
    LINEAR = "Linear"
    SQUARE = "Square"
    SQUARE_ROOT = "SquareRoot"
    POWER = "Power"
    AVERAGE = "Average"
    WEIGHTED_AVERAGE = "WeightedAverage"
    PRODUCT = "Product"
    GEOMETRIC_MEAN = "GeometricMean"


class CorrelationType(Enum):
    """Correlation type for random Linear parameter generation."""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    ANY = "any"


class ExportMode(Enum):
    """Point cloud export mode."""
    UNIFORM = "Uniform"
    HEAD_ONLY = "HeadOnly"
    HEAD_FOCUSED = "HeadFocused"


# ==================== Data Classes ====================

@dataclass
class DNAConfig:
    """Configuration for a single DNA parameter."""
    dna_name: str
    default_value: float = 0.5
    is_varying: bool = False
    segments: int = 5

    def to_dict(self) -> Dict:
        return {
            "dnaName": self.dna_name,
            "defaultValue": self.default_value,
            "isVarying": self.is_varying,
            "segments": self.segments
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'DNAConfig':
        return cls(
            dna_name=data.get("dnaName", ""),
            default_value=data.get("defaultValue", 0.5),
            is_varying=data.get("isVarying", False),
            segments=data.get("segments", 5)
        )


@dataclass
class ChildConfig:
    """Configuration for a child node (target of causal relationship)."""
    target_dna: str
    alpha: float = 0.8

    def to_dict(self) -> Dict:
        return {
            "targetDNA": self.target_dna,
            "alpha": self.alpha
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'ChildConfig':
        return cls(
            target_dna=data.get("targetDNA", ""),
            alpha=data.get("alpha", 0.8)
        )


@dataclass
class BoundedRelationship:
    """A bounded causal relationship between DNA parameters."""
    source: str
    target: str
    function_type: Union[BoundedFunctionType, str] = BoundedFunctionType.LINEAR
    param_a: float = 1.0
    param_b: float = 0.0
    weight: float = 1.0

    def to_dict(self) -> Dict:
        func_type = self.function_type.value if isinstance(self.function_type, BoundedFunctionType) else self.function_type
        return {
            "source": self.source,
            "target": self.target,
            "functionType": func_type,
            "paramA": self.param_a,
            "paramB": self.param_b,
            "weight": self.weight
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'BoundedRelationship':
        return cls(
            source=data.get("source", ""),
            target=data.get("target", ""),
            function_type=data.get("functionType", "Linear"),
            param_a=data.get("paramA", 1.0),
            param_b=data.get("paramB", 0.0),
            weight=data.get("weight", 1.0)
        )


@dataclass
class GenerationResult:
    """Result of Cartesian dataset generation."""
    success: bool
    output_path: str = ""
    samples_generated: int = 0
    error_message: str = ""
    duration_seconds: float = 0.0


@dataclass
class ProgressInfo:
    """Generation progress information."""
    current: int = 0
    total: int = 0
    percent: float = 0.0
    message: str = ""


# ==================== DNA Categories ====================

FACE_DNAS = [
    "headSize", "headWidth", "foreheadSize", "foreheadPosition",
    "eyeSize", "eyeSpacing", "eyeRotation",
    "noseSize", "noseWidth", "nosePronounced", "noseInclination",
    "nosePosition", "noseFlatten", "noseCurve",
    "mouthSize", "lipsSize",
    "cheekSize", "cheekPosition", "lowCheekPosition", "lowCheekPronounced",
    "jawsSize", "jawsPosition", "chinSize", "chinPosition", "chinPronounced",
    "mandibleSize", "earsSize", "earsPosition", "earsRotation"
]

BODY_DNAS = [
    "height", "bodyFitness", "belly", "waist", "breastSize", "gluteusSize",
    "upperWeight", "lowerWeight", "upperMuscle", "lowerMuscle",
    "armLength", "armWidth", "forearmLength", "forearmWidth", "handsSize",
    "legsSize", "legSeparation", "feetSize", "neckThickness"
]

EXCLUDED_DNAS = ["skinRedness", "skinGreenness", "skinBlueness"]


# ==================== Main Controller ====================

class CartesianController:
    """
    Controller for UMA Cartesian Dataset Generator.

    Usage:
        controller = CartesianController()
        controller.connect()
        controller.set_dna_config("headSize", is_varying=True, segments=3)
        controller.generate()
        controller.disconnect()
    """

    def __init__(self, host: str = "localhost", port: int = 9999):
        self.host = host
        self.port = port
        self._socket: Optional[socket.socket] = None
        self._connected = False
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_reader = threading.Event()
        self._pending_responses: Dict[str, Queue] = {}
        self._response_lock = threading.Lock()
        self._buffer = ""
        self._on_progress: Optional[Callable[[ProgressInfo], None]] = None
        self._on_complete: Optional[Callable[[GenerationResult], None]] = None

    @property
    def connected(self) -> bool:
        return self._connected and self._socket is not None

    # ==================== Connection ====================

    def connect(self, timeout: float = 10.0) -> bool:
        """Connect to Unity application."""
        if self._connected:
            return True

        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.settimeout(timeout)
            self._socket.connect((self.host, self.port))
            self._socket.settimeout(None)
            self._connected = True

            self._stop_reader.clear()
            self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
            self._reader_thread.start()

            time.sleep(0.1)
            print(f"[CartesianController] Connected to Unity at {self.host}:{self.port}")
            return True

        except Exception as e:
            print(f"[CartesianController] Failed to connect: {e}")
            self._connected = False
            if self._socket:
                self._socket.close()
                self._socket = None
            return False

    def disconnect(self):
        """Disconnect from Unity."""
        self._stop_reader.set()
        self._connected = False

        if self._socket:
            try:
                self._socket.close()
            except:
                pass
            self._socket = None

        if self._reader_thread and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=1.0)

        print("[CartesianController] Disconnected from Unity")

    def _reader_loop(self):
        """Background thread for reading server responses."""
        while not self._stop_reader.is_set() and self._connected:
            try:
                if not self._socket:
                    break

                self._socket.settimeout(0.1)
                try:
                    data = self._socket.recv(4096)
                except socket.timeout:
                    continue

                if not data:
                    break

                self._buffer += data.decode('utf-8')

                while '\n' in self._buffer:
                    line, self._buffer = self._buffer.split('\n', 1)
                    line = line.strip()
                    if line:
                        self._handle_message(line)

            except Exception as e:
                if self._connected:
                    print(f"[CartesianController] Reader error: {e}")
                break

        self._connected = False

    def _handle_message(self, message: str):
        """Handle incoming message from Unity."""
        try:
            data = json.loads(message)

            request_id = data.get("requestId", "")
            if request_id:
                with self._response_lock:
                    if request_id in self._pending_responses:
                        self._pending_responses[request_id].put(data)
                        return

            event_type = data.get("eventType", "")
            if event_type == "progress" and self._on_progress:
                self._on_progress(ProgressInfo(
                    current=data.get("data", {}).get("current", 0),
                    total=data.get("data", {}).get("total", 0),
                    percent=data.get("data", {}).get("percent", 0.0),
                    message=data.get("data", {}).get("message", "")
                ))
            elif event_type == "complete" and self._on_complete:
                self._on_complete(GenerationResult(
                    success=data.get("data", {}).get("success", False),
                    output_path=data.get("data", {}).get("outputPath", ""),
                    samples_generated=data.get("data", {}).get("samplesGenerated", 0),
                    error_message=data.get("data", {}).get("error", "")
                ))

        except json.JSONDecodeError:
            pass

    def _send_command(self, command: str, parameters: Optional[Dict] = None,
                      timeout: float = 30.0) -> Dict:
        """Send command to Unity and wait for response."""
        if not self._connected:
            raise ConnectionError("Not connected to Unity")

        request_id = uuid.uuid4().hex[:8]

        if not command.startswith("cartesian_"):
            command = f"cartesian_{command}"

        message = {
            "id": request_id,
            "timestamp": int(time.time() * 1000),
            "command": command,
            "parameters": parameters or {}
        }

        response_queue = Queue()
        with self._response_lock:
            self._pending_responses[request_id] = response_queue

        try:
            json_str = json.dumps(message) + "\n"
            self._socket.sendall(json_str.encode('utf-8'))

            try:
                return response_queue.get(timeout=timeout)
            except Empty:
                raise TimeoutError(f"Timeout waiting for response to {command}")

        finally:
            with self._response_lock:
                self._pending_responses.pop(request_id, None)

    # ==================== Status Commands ====================

    def get_status(self) -> Dict:
        """Get current Cartesian generator status."""
        response = self._send_command("get_status")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to get status"))
        return response.get("data", {})

    def get_sample_count(self) -> Dict:
        """Get total sample count based on current configuration."""
        response = self._send_command("get_sample_count")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to get sample count"))
        return response.get("data", {})

    # ==================== DNA Configuration ====================

    def get_dna_list(self) -> List[str]:
        """Get all available DNA parameter names from Unity."""
        response = self._send_command("get_dna_list")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to get DNA list"))

        dna_str = response.get("data", {}).get("dnaParameters", "")
        return [d for d in dna_str.split(",") if d]

    def set_dna_config(self, dna_name: str,
                       default_value: Optional[float] = None,
                       is_varying: Optional[bool] = None,
                       segments: Optional[int] = None) -> Dict:
        """Set configuration for a single DNA parameter."""
        params = {"dnaName": dna_name}
        if default_value is not None:
            params["defaultValue"] = max(0.0, min(1.0, default_value))
        if is_varying is not None:
            params["isVarying"] = is_varying
        if segments is not None:
            params["segments"] = max(2, segments)

        response = self._send_command("set_dna_config", params)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", f"Failed to set DNA config for {dna_name}"))
        return response.get("data", {})

    def set_dna_configs(self, configs: List[DNAConfig]) -> int:
        """Set configurations for multiple DNA parameters."""
        configs_json = json.dumps([c.to_dict() for c in configs])

        response = self._send_command("set_dna_configs", {"configs": configs_json})
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to set DNA configs"))
        return response.get("data", {}).get("updatedCount", 0)

    def get_dna_configs(self) -> List[DNAConfig]:
        """Get all DNA configurations."""
        response = self._send_command("get_dna_configs")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to get DNA configs"))

        configs_json = response.get("data", {}).get("configs", "{}")
        configs_data = json.loads(configs_json)
        items = configs_data.get("items", []) if isinstance(configs_data, dict) else configs_data
        return [DNAConfig.from_dict(c) for c in items]

    def reset_all_dnas(self):
        """Reset all DNAs to non-varying with default values."""
        configs = self.get_dna_configs()
        for cfg in configs:
            if cfg.is_varying:
                self.set_dna_config(cfg.dna_name, is_varying=False, default_value=0.5)

    def auto_check_causal_dnas(self) -> int:
        """Automatically mark DNAs in causal relationships as varying."""
        response = self._send_command("auto_check_causal")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to auto-check causal DNAs"))
        return response.get("data", {}).get("varyingCount", 0)

    # ==================== Child Node Configuration ====================

    def set_child_alpha(self, target_dna: str, alpha: float = 0.8) -> Dict:
        """Set alpha value for a child node."""
        response = self._send_command("set_child_alpha", {
            "targetDNA": target_dna,
            "alpha": max(0.0, min(1.0, alpha))
        })
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", f"Failed to set alpha for {target_dna}"))
        return response.get("data", {})

    def get_child_alphas(self) -> List[ChildConfig]:
        """Get all child node configurations."""
        response = self._send_command("get_child_alphas")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to get child alphas"))

        configs_json = response.get("data", {}).get("childConfigs", "{}")
        configs_data = json.loads(configs_json)
        items = configs_data.get("items", []) if isinstance(configs_data, dict) else configs_data
        return [ChildConfig.from_dict(c) for c in items]

    # ==================== Relationship Management ====================

    def add_relationship(self, source: str, target: str,
                        function_type: Union[BoundedFunctionType, str] = "Linear",
                        param_a: float = 1.0, param_b: float = 0.0,
                        weight: float = 1.0,
                        random_params: bool = False,
                        correlation: CorrelationType = CorrelationType.POSITIVE) -> str:
        """Add a bounded causal relationship."""
        func_type = function_type.value if isinstance(function_type, BoundedFunctionType) else function_type
        corr = correlation.value if isinstance(correlation, CorrelationType) else correlation

        params = {
            "source": source,
            "target": target,
            "functionType": func_type,
            "paramA": param_a,
            "paramB": param_b,
            "weight": weight,
            "randomParams": random_params,
            "correlation": corr
        }

        response = self._send_command("add_relationship", params)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to add relationship"))
        return response.get("data", {}).get("description", "")

    def add_equal_relationship(self, source: str, target: str) -> str:
        """Add Equal relationship: target = source."""
        return self.add_relationship(source, target, BoundedFunctionType.LINEAR, 1.0, 0.0)

    def add_minus_relationship(self, source: str, target: str) -> str:
        """Add Minus relationship: target = 1 - source."""
        return self.add_relationship(source, target, BoundedFunctionType.LINEAR, -1.0, 1.0)

    def add_square_relationship(self, source: str, target: str) -> str:
        """Add Square relationship: target = source^2."""
        return self.add_relationship(source, target, BoundedFunctionType.SQUARE)

    def add_random_linear_relationship(self, source: str, target: str,
                                        correlation: CorrelationType = CorrelationType.POSITIVE) -> str:
        """Add Linear relationship with randomly generated valid parameters."""
        return self.add_relationship(source, target, BoundedFunctionType.LINEAR,
                                     random_params=True, correlation=correlation)

    def get_relationships(self) -> List[BoundedRelationship]:
        """Get all bounded causal relationships."""
        response = self._send_command("get_relationships")
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to get relationships"))

        rels_json = response.get("data", {}).get("relationships", "{}")
        rels_data = json.loads(rels_json)
        items = rels_data.get("items", []) if isinstance(rels_data, dict) else rels_data
        return [BoundedRelationship.from_dict(r) for r in items]

    def clear_relationships(self) -> bool:
        """Clear all causal relationships."""
        response = self._send_command("clear_relationships")
        return response.get("status") == "ok"

    # ==================== Parameter Validation ====================

    def validate_linear_params(self, param_a: float, param_b: float) -> Dict:
        """Validate Linear function parameters."""
        response = self._send_command("validate_linear_params", {
            "paramA": param_a,
            "paramB": param_b
        })
        return response.get("data", {})

    def generate_random_params(self, function_type: BoundedFunctionType = BoundedFunctionType.LINEAR,
                                correlation: CorrelationType = CorrelationType.POSITIVE) -> Dict:
        """Generate random valid parameters for a function type."""
        func_type = function_type.value if isinstance(function_type, BoundedFunctionType) else function_type
        corr = correlation.value if isinstance(correlation, CorrelationType) else correlation

        response = self._send_command("generate_random_params", {
            "functionType": func_type,
            "correlation": corr
        })
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to generate random params"))
        return response.get("data", {})

    # ==================== Export Settings ====================

    def set_export_settings(self, dataset_name: Optional[str] = None,
                            points_per_sample: Optional[int] = None,
                            output_path: Optional[str] = None,
                            export_mode: Optional[ExportMode] = None,
                            export_fbx: Optional[bool] = None,
                            enable_disjoint_split: Optional[bool] = None,
                            split_ratio_train: Optional[int] = None,
                            split_ratio_val: Optional[int] = None,
                            split_ratio_test: Optional[int] = None,
                            split_random_seed: Optional[int] = None) -> Dict:
        """Set export settings for generation.

        Args:
            dataset_name: Name prefix for the dataset
            points_per_sample: Number of points per point cloud sample
            output_path: Base output directory
            export_mode: Point cloud export mode (Uniform, HeadOnly, HeadFocused)
            export_fbx: Also export a baked FBX mesh per sample alongside the PLY
            enable_disjoint_split: Enable generation of disjoint val/test sets
            split_ratio_train: Split ratio for training set (default 5 in 5:1:1)
            split_ratio_val: Split ratio for validation set (default 1 in 5:1:1)
            split_ratio_test: Split ratio for test set (default 1 in 5:1:1)
            split_random_seed: Random seed for val/test sampling (-1 for time-based)
        """
        params = {}
        if dataset_name is not None:
            params["datasetName"] = dataset_name
        if points_per_sample is not None:
            params["pointsPerSample"] = max(100, points_per_sample)
        if output_path is not None:
            params["outputPath"] = output_path
        if export_mode is not None:
            mode_str = export_mode.value if isinstance(export_mode, ExportMode) else export_mode
            params["exportMode"] = mode_str
        if export_fbx is not None:
            params["exportFBX"] = export_fbx

        # Disjoint split settings
        if enable_disjoint_split is not None:
            params["enableDisjointSplit"] = enable_disjoint_split
        if split_ratio_train is not None:
            params["splitRatioTrain"] = max(1, split_ratio_train)
        if split_ratio_val is not None:
            params["splitRatioVal"] = max(1, split_ratio_val)
        if split_ratio_test is not None:
            params["splitRatioTest"] = max(1, split_ratio_test)
        if split_random_seed is not None:
            params["splitRandomSeed"] = split_random_seed

        response = self._send_command("set_export_settings", params)
        if response.get("status") != "ok":
            raise RuntimeError(response.get("message", "Failed to set export settings"))
        return response.get("data", {})

    def enable_fbx_export(self, enable: bool = True) -> Dict:
        """Enable or disable FBX mesh export alongside each PLY point cloud.

        When enabled, each sample produces both a .ply point cloud and a .fbx
        mesh file containing the baked static geometry with normals and UVs.

        Args:
            enable: True to enable FBX export, False to disable
        """
        return self.set_export_settings(export_fbx=enable)

    def enable_disjoint_split(self, enable: bool = True,
                               ratio_train: int = 5,
                               ratio_val: int = 1,
                               ratio_test: int = 1,
                               random_seed: int = 42) -> Dict:
        """Enable or disable disjoint train/val/test split generation.

        When enabled, generates:
        - Training set: Cartesian grid (same as before)
        - Validation set: Random samples with DNA values NOT in training grid
        - Test set: Random samples with DNA values NOT in training or val sets

        Args:
            enable: Whether to enable disjoint split
            ratio_train: Ratio for training set (default 5)
            ratio_val: Ratio for validation set (default 1)
            ratio_test: Ratio for test set (default 1)
            random_seed: Random seed for val/test sampling

        Example:
            # Enable 5:1:1 split (default)
            controller.enable_disjoint_split(True)

            # Custom 8:1:1 split
            controller.enable_disjoint_split(True, ratio_train=8)

            # Disable
            controller.enable_disjoint_split(False)
        """
        return self.set_export_settings(
            enable_disjoint_split=enable,
            split_ratio_train=ratio_train,
            split_ratio_val=ratio_val,
            split_ratio_test=ratio_test,
            split_random_seed=random_seed
        )

    # ==================== Generation Control ====================

    def generate(self, dataset_name: Optional[str] = None,
                 output_path: Optional[str] = None,
                 points_per_sample: Optional[int] = None,
                 export_fbx: Optional[bool] = None,
                 wait_for_completion: bool = True,
                 progress_callback: Optional[Callable[[ProgressInfo], None]] = None,
                 timeout: float = 3600.0,
                 enable_disjoint_split: Optional[bool] = None,
                 split_ratio_train: Optional[int] = None,
                 split_ratio_val: Optional[int] = None,
                 split_ratio_test: Optional[int] = None,
                 split_random_seed: Optional[int] = None) -> GenerationResult:
        """Start Cartesian dataset generation.

        Args:
            dataset_name: Name prefix for the dataset
            output_path: Base output directory
            points_per_sample: Number of points per point cloud sample
            export_fbx: Also export a baked FBX mesh per sample alongside the PLY
            wait_for_completion: Whether to wait for generation to complete
            progress_callback: Callback for progress updates
            timeout: Timeout in seconds
            enable_disjoint_split: Enable generation of disjoint val/test sets
            split_ratio_train: Split ratio for training set (default 5 in 5:1:1)
            split_ratio_val: Split ratio for validation set (default 1 in 5:1:1)
            split_ratio_test: Split ratio for test set (default 1 in 5:1:1)
            split_random_seed: Random seed for val/test sampling
        """
        params = {}
        if dataset_name is not None:
            params["datasetName"] = dataset_name
        if output_path is not None:
            params["outputPath"] = output_path
        if points_per_sample is not None:
            params["pointsPerSample"] = points_per_sample
        if export_fbx is not None:
            params["exportFBX"] = export_fbx

        # Disjoint split settings
        if enable_disjoint_split is not None:
            params["enableDisjointSplit"] = enable_disjoint_split
        if split_ratio_train is not None:
            params["splitRatioTrain"] = max(1, split_ratio_train)
        if split_ratio_val is not None:
            params["splitRatioVal"] = max(1, split_ratio_val)
        if split_ratio_test is not None:
            params["splitRatioTest"] = max(1, split_ratio_test)
        if split_random_seed is not None:
            params["splitRandomSeed"] = split_random_seed

        old_callback = self._on_progress
        if progress_callback:
            self._on_progress = progress_callback

        start_time = time.time()

        try:
            response = self._send_command("generate", params)

            if response.get("status") == "busy":
                raise RuntimeError("Generation already in progress")
            if response.get("status") != "ok":
                raise RuntimeError(response.get("message", "Failed to start generation"))

            total_samples = response.get("data", {}).get("totalSamples", 0)
            print(f"[CartesianController] Starting generation of {total_samples} samples...")

            if not wait_for_completion:
                return GenerationResult(success=True)

            # Wait for completion
            while True:
                status = self.get_status()

                if not status.get("isGenerating", False):
                    break

                if time.time() - start_time > timeout:
                    self.cancel()
                    raise TimeoutError("Generation timeout")

                time.sleep(0.5)

            duration = time.time() - start_time

            return GenerationResult(
                success=True,
                output_path=status.get("outputPath", ""),
                samples_generated=status.get("currentSample", 0),
                duration_seconds=duration
            )

        finally:
            self._on_progress = old_callback

    def cancel(self) -> bool:
        """Cancel current generation."""
        response = self._send_command("cancel")
        return response.get("status") == "ok"

    # ==================== Callback Registration ====================

    def on_progress(self, callback: Callable[[ProgressInfo], None]):
        """Register callback for progress updates."""
        self._on_progress = callback

    def on_complete(self, callback: Callable[[GenerationResult], None]):
        """Register callback for generation completion."""
        self._on_complete = callback


# ==================== Convenience Functions ====================

def create_controller(host: str = "localhost", port: int = 9999) -> CartesianController:
    """Create and connect a CartesianController."""
    controller = CartesianController(host, port)
    if not controller.connect():
        raise ConnectionError("Failed to connect to Unity")
    return controller
