"""Hardware detection and local model tier recommendation."""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Literal

import psutil
from pydantic import BaseModel, Field

from backend.app.core.logging import get_logger

logger = get_logger("code_ai.hardware.profiler")

_PROBE_TIMEOUT_SECONDS = 3.0


class OsInfo(BaseModel):
    """Detected operating system metadata."""

    system: str
    release: str
    version: str
    architecture: str


class RuntimeInfo(BaseModel):
    """Detected Python and local inference CLI runtime availability."""

    python_version: str
    python_executable: str
    ollama_installed: bool = False
    ollama_version: str | None = None


class CpuInfo(BaseModel):
    """Detected CPU metadata."""

    model: str | None = None
    physical_cores: int | None = None
    logical_cores: int | None = None


class MemoryInfo(BaseModel):
    """Detected system RAM in megabytes."""

    total_mb: int | None = None
    available_mb: int | None = None


class DiskInfo(BaseModel):
    """Detected disk space for the target path."""

    path: str
    total_gb: float | None = None
    free_gb: float | None = None


class AcceleratorInfo(BaseModel):
    """Availability of hardware acceleration backends."""

    cuda_available: bool = False
    rocm_available: bool = False
    metal_available: bool = False
    cuda_version: str | None = None
    notes: list[str] = Field(default_factory=list)


class GpuInfo(BaseModel):
    """Detected GPU device metadata."""

    name: str
    vendor: Literal["nvidia", "amd", "apple", "unknown"] = "unknown"
    backend: Literal["cuda", "rocm", "metal", "unknown"] = "unknown"
    vram_total_mb: int | None = None
    vram_free_mb: int | None = None
    driver_version: str | None = None
    unified_memory: bool = False


class ModelRecommendation(BaseModel):
    """Conservative local model size and quantization guidance."""

    tier: str
    recommended_parameter_sizes: list[str]
    recommended_quantizations: list[str]
    estimated_memory_gb: str
    execution_mode: Literal["gpu", "hybrid", "cpu", "unknown"]
    gpu_acceleration_available: bool
    cpu_inference_practical: bool
    max_context_hint: str
    rationale: str
    caveat: str = (
        "Estimates are approximate and do not guarantee a model will fit; "
        "context length (KV cache) and runtime overhead consume additional memory."
    )
    warnings: list[str] = Field(default_factory=list)


class HardwareProfile(BaseModel):
    """Complete hardware snapshot and model recommendations."""

    os: OsInfo
    runtime: RuntimeInfo
    cpu: CpuInfo
    memory: MemoryInfo
    disk: DiskInfo
    accelerators: AcceleratorInfo
    gpus: list[GpuInfo] = Field(default_factory=list)
    detection_warnings: list[str] = Field(default_factory=list)
    recommendation: ModelRecommendation


def _run_probe(cmd: list[str], timeout_s: float = _PROBE_TIMEOUT_SECONDS) -> str | None:
    """Execute a read-only CLI probe safely and return stdout on success."""
    if shutil.which(cmd[0]) is None:
        return None
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("Hardware probe failed", extra={"command": cmd[0], "error": str(exc)})
        return None

    if completed.returncode != 0:
        logger.debug(
            "Hardware probe exited non-zero",
            extra={"command": cmd[0], "returncode": completed.returncode},
        )
        return None
    return completed.stdout.strip()


def _parse_int_or_none(value: str) -> int | None:
    """Parse an integer string, returning None for non-numeric tokens."""
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        return int(float(cleaned))
    except ValueError:
        return None


def _detect_os(warnings: list[str]) -> OsInfo:
    try:
        return OsInfo(
            system=platform.system() or "unknown",
            release=platform.release() or "unknown",
            version=platform.version() or "unknown",
            architecture=platform.machine() or "unknown",
        )
    except Exception as exc:  # pragma: no cover - defensive
        warnings.append(f"OS detection failed: {exc}")
        return OsInfo(
            system="unknown", release="unknown", version="unknown", architecture="unknown"
        )


def _detect_cpu(warnings: list[str]) -> CpuInfo:
    model: str | None = None
    physical_cores: int | None = None
    logical_cores: int | None = None

    try:
        raw_model = platform.processor().strip()
        model = raw_model or None
    except Exception as exc:
        warnings.append(f"CPU model detection failed: {exc}")

    try:
        physical_cores = psutil.cpu_count(logical=False)
        logical_cores = psutil.cpu_count(logical=True)
    except Exception as exc:
        warnings.append(f"psutil CPU count failed: {exc}")

    if logical_cores is None:
        logical_cores = os.cpu_count()

    return CpuInfo(
        model=model,
        physical_cores=physical_cores,
        logical_cores=logical_cores,
    )


def _detect_memory(warnings: list[str]) -> MemoryInfo:
    try:
        vm = psutil.virtual_memory()
        return MemoryInfo(
            total_mb=int(vm.total // (1024 * 1024)),
            available_mb=int(vm.available // (1024 * 1024)),
        )
    except Exception as exc:
        warnings.append(f"Memory detection failed: {exc}")
        return MemoryInfo()


def _detect_disk(target_path: Path, warnings: list[str]) -> DiskInfo:
    resolved = str(target_path)
    try:
        usage = shutil.disk_usage(target_path)
        gib = 1024**3
        return DiskInfo(
            path=resolved,
            total_gb=round(usage.total / gib, 2),
            free_gb=round(usage.free / gib, 2),
        )
    except Exception as exc:
        warnings.append(f"Disk detection failed for {resolved}: {exc}")
        return DiskInfo(path=resolved)


def _probe_cuda_version() -> str | None:
    """Read CUDA version from nvidia-smi summary or nvcc if available."""
    smi_out = _run_probe(["nvidia-smi"])
    if smi_out:
        match = re.search(r"CUDA Version:\s*([0-9]+(?:\.[0-9]+)?)", smi_out)
        if match:
            return match.group(1)

    nvcc_out = _run_probe(["nvcc", "--version"])
    if nvcc_out:
        match = re.search(r"release\s+([0-9]+\.[0-9]+)", nvcc_out)
        if match:
            return match.group(1)
    return None


def _probe_nvidia_gpus(warnings: list[str]) -> tuple[list[GpuInfo], str | None]:
    output = _run_probe(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.free,driver_version",
            "--format=csv,noheader,nounits",
        ]
    )
    if not output:
        return [], None

    gpus: list[GpuInfo] = []
    for line in output.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 4:
            warnings.append(f"Unexpected nvidia-smi output line: {line}")
            continue
        gpus.append(
            GpuInfo(
                name=parts[0] or "NVIDIA GPU",
                vendor="nvidia",
                backend="cuda",
                vram_total_mb=_parse_int_or_none(parts[1]),
                vram_free_mb=_parse_int_or_none(parts[2]),
                driver_version=parts[3] or None,
                unified_memory=False,
            )
        )

    cuda_version = _probe_cuda_version() if gpus else None
    return gpus, cuda_version


def _probe_rocm_gpus(warnings: list[str]) -> list[GpuInfo]:
    output = _run_probe(["rocm-smi", "--showproductname", "--showmeminfo", "vram", "--json"])
    if not output:
        return []

    try:
        data = json.loads(output)
    except json.JSONDecodeError as exc:
        warnings.append(f"Failed to parse rocm-smi JSON output: {exc}")
        return []

    if not isinstance(data, dict):
        return []

    gpus: list[GpuInfo] = []
    for key, entry in data.items():
        if not isinstance(entry, dict) or not str(key).lower().startswith("card"):
            continue
        name = str(
            entry.get("Card series")
            or entry.get("Card Series")
            or entry.get("Card model")
            or "AMD ROCm GPU"
        )
        total_bytes = _parse_int_or_none(str(entry.get("VRAM Total Memory (B)", "")))
        used_bytes = _parse_int_or_none(str(entry.get("VRAM Total Used Memory (B)", "")))
        total_mb = total_bytes // (1024 * 1024) if total_bytes is not None else None
        free_mb = (
            max(0, (total_bytes - used_bytes) // (1024 * 1024))
            if total_bytes is not None and used_bytes is not None
            else None
        )
        gpus.append(
            GpuInfo(
                name=name,
                vendor="amd",
                backend="rocm",
                vram_total_mb=total_mb,
                vram_free_mb=free_mb,
                unified_memory=False,
            )
        )
    return gpus


def _probe_metal_gpus(os_info: OsInfo, warnings: list[str]) -> list[GpuInfo]:
    if os_info.system != "Darwin":
        return []

    output = _run_probe(["system_profiler", "SPDisplaysDataType", "-json"])
    if not output:
        if os_info.architecture.lower() in {"arm64", "aarch64"}:
            warnings.append("macOS arm64 detected, but system_profiler did not report GPU details.")
        return []

    try:
        payload = json.loads(output)
    except json.JSONDecodeError as exc:
        warnings.append(f"Failed to parse system_profiler output: {exc}")
        return []

    displays = payload.get("SPDisplaysDataType", []) if isinstance(payload, dict) else []
    gpus: list[GpuInfo] = []
    for item in displays:
        if not isinstance(item, dict):
            continue
        metal_flag = str(item.get("spdisplays_mtlgpufamilysupport", "")).lower()
        name = str(item.get("sppci_model") or "Apple GPU")
        is_metal = (
            "metal" in metal_flag or "spdisplays_metal" in metal_flag or "apple" in name.lower()
        )
        if not is_metal:
            continue
        is_unified = "apple" in name.lower() or os_info.architecture.lower() in {"arm64", "aarch64"}
        gpus.append(
            GpuInfo(
                name=name,
                vendor="apple",
                backend="metal",
                vram_total_mb=None,
                vram_free_mb=None,
                unified_memory=is_unified,
            )
        )
    return gpus


def _detect_accelerators_and_gpus(
    os_info: OsInfo, warnings: list[str]
) -> tuple[AcceleratorInfo, list[GpuInfo]]:
    gpus: list[GpuInfo] = []
    notes: list[str] = []

    nvidia_gpus, cuda_version = _probe_nvidia_gpus(warnings)
    gpus.extend(nvidia_gpus)

    rocm_gpus = _probe_rocm_gpus(warnings)
    gpus.extend(rocm_gpus)

    metal_gpus = _probe_metal_gpus(os_info, warnings)
    gpus.extend(metal_gpus)

    cuda_available = len(nvidia_gpus) > 0
    rocm_available = len(rocm_gpus) > 0
    metal_available = len(metal_gpus) > 0

    if not any((cuda_available, rocm_available, metal_available)):
        notes.append("No CUDA, ROCm, or Metal GPU accelerator detected; defaulting to CPU.")

    return (
        AcceleratorInfo(
            cuda_available=cuda_available,
            rocm_available=rocm_available,
            metal_available=metal_available,
            cuda_version=cuda_version,
            notes=notes,
        ),
        gpus,
    )


_DEDICATED_GPU_TIERS: tuple[
    tuple[float, str, list[str], list[str], str, Literal["gpu", "hybrid"], str], ...
] = (
    (
        24.0,
        "gpu-xl",
        ["14B", "32B"],
        ["Q4_K_M", "Q5_K_M", "Q8_0"],
        "~10-22 GB VRAM (weights + context)",
        "gpu",
        "16k-32k",
    ),
    (
        12.0,
        "gpu-large",
        ["7B", "14B"],
        ["Q4_K_M", "Q5_K_M", "Q6_K"],
        "~6-11 GB VRAM (weights + context)",
        "gpu",
        "8k-16k",
    ),
    (
        6.0,
        "gpu-medium",
        ["3B", "7B", "8B"],
        ["Q4_K_M", "Q4_K_S", "Q5_K_M"],
        "~3-6.5 GB VRAM (weights + context)",
        "gpu",
        "4k-8k",
    ),
    (
        3.5,
        "gpu-small",
        ["1.5B", "3B", "7B (partial offload)"],
        ["Q4_K_M", "Q4_0", "Q3_K_M"],
        "~1.5-4 GB VRAM + system RAM",
        "hybrid",
        "4k",
    ),
)

_CPU_RAM_TIERS: tuple[tuple[float, str, list[str], list[str], str, str], ...] = (
    (32.0, "cpu-large", ["7B", "14B"], ["Q4_K_M", "Q5_K_M"], "~5-11 GB RAM", "8k"),
    (16.0, "cpu-medium", ["3B", "7B", "8B"], ["Q4_K_M", "Q4_K_S"], "~2.5-6 GB RAM", "4k-8k"),
    (8.0, "cpu-small", ["1.5B", "3B"], ["Q4_K_M", "Q4_0"], "~1.5-3 GB RAM", "4k"),
)

_METAL_RAM_TIERS: tuple[tuple[float, str, list[str], list[str], str, str], ...] = (
    (32.0, "metal-large", ["14B", "32B"], ["Q4_K_M", "Q5_K_M"], "~10-22 GB unified", "16k-32k"),
    (16.0, "metal-medium", ["7B", "14B (Q4)"], ["Q4_K_M", "Q5_K_M"], "~5-10 GB unified", "8k-16k"),
    (
        8.0,
        "metal-small",
        ["1.5B", "3B", "7B (Q4_K_S)"],
        ["Q4_K_M", "Q4_K_S"],
        "~1.5-5 GB unified",
        "4k",
    ),
)


def recommend_model_tiers(
    memory: MemoryInfo,
    disk: DiskInfo,
    accelerators: AcceleratorInfo,
    gpus: list[GpuInfo],
) -> ModelRecommendation:
    """Compute conservative model size and quantization tiers from detected resources."""
    warnings: list[str] = []

    if disk.free_gb is not None and disk.free_gb < 15.0:
        warnings.append(
            f"Low free disk space ({disk.free_gb:.1f} GB); larger quantized models need 5-20 GB."
        )

    vram_values_mb = [gpu.vram_total_mb for gpu in gpus if gpu.vram_total_mb is not None]
    ram_gb = memory.total_mb / 1024.0 if memory.total_mb is not None else None
    gpu_accel = (
        accelerators.cuda_available or accelerators.rocm_available or accelerators.metal_available
    )
    cpu_practical = ram_gb is not None and ram_gb >= 8.0

    if vram_values_mb:
        max_vram_gb = max(vram_values_mb) / 1024.0
        for min_gb, tier, sizes, quants, est_mem, mode, ctx in _DEDICATED_GPU_TIERS:
            if max_vram_gb >= min_gb:
                return ModelRecommendation(
                    tier=tier,
                    recommended_parameter_sizes=sizes,
                    recommended_quantizations=quants,
                    estimated_memory_gb=est_mem,
                    execution_mode=mode,
                    gpu_acceleration_available=gpu_accel,
                    cpu_inference_practical=cpu_practical,
                    max_context_hint=ctx,
                    rationale=(
                        f"Detected {max_vram_gb:.1f} GB dedicated GPU VRAM; sizing leaves headroom "
                        "for KV cache and runtime overhead."
                    ),
                    warnings=warnings,
                )
        warnings.append(
            f"Detected GPU has only {max_vram_gb:.1f} GB VRAM; falling back to CPU/hybrid sizing."
        )

    has_unified_metal = accelerators.metal_available and any(gpu.unified_memory for gpu in gpus)
    if has_unified_metal and ram_gb is not None:
        for min_gb, tier, sizes, quants, est_mem, ctx in _METAL_RAM_TIERS:
            if ram_gb >= min_gb:
                return ModelRecommendation(
                    tier=tier,
                    recommended_parameter_sizes=sizes,
                    recommended_quantizations=quants,
                    estimated_memory_gb=est_mem,
                    execution_mode="gpu",
                    gpu_acceleration_available=True,
                    cpu_inference_practical=cpu_practical,
                    max_context_hint=ctx,
                    rationale=f"Apple Metal unified memory ({ram_gb:.1f} GB total RAM) detected.",
                    warnings=warnings,
                )

    if gpus and not vram_values_mb and not has_unified_metal:
        warnings.append(
            "GPU detected but VRAM capacity could not be read; avoiding VRAM assumptions."
        )

    if ram_gb is None:
        warnings.append("System RAM could not be detected; returning minimal conservative tier.")
        return ModelRecommendation(
            tier="unknown",
            recommended_parameter_sizes=["1.5B", "3B"],
            recommended_quantizations=["Q4_K_M"],
            estimated_memory_gb="~1.5-3 GB RAM/VRAM",
            execution_mode="unknown",
            gpu_acceleration_available=gpu_accel,
            cpu_inference_practical=False,
            max_context_hint="4k",
            rationale=(
                "Insufficient hardware telemetry; verify memory capacity before loading models."
            ),
            warnings=warnings,
        )

    for min_gb, tier, sizes, quants, est_mem, ctx in _CPU_RAM_TIERS:
        if ram_gb >= min_gb:
            return ModelRecommendation(
                tier=tier,
                recommended_parameter_sizes=sizes,
                recommended_quantizations=quants,
                estimated_memory_gb=est_mem,
                execution_mode="cpu",
                gpu_acceleration_available=gpu_accel,
                cpu_inference_practical=True,
                max_context_hint=ctx,
                rationale=(
                    f"CPU inference based on {ram_gb:.1f} GB system RAM without dedicated GPU VRAM."
                ),
                warnings=warnings,
            )

    warnings.append(
        f"Detected only {ram_gb:.1f} GB system RAM; expect slow or limited local inference."
    )
    return ModelRecommendation(
        tier="constrained",
        recommended_parameter_sizes=["0.5B", "1.5B"],
        recommended_quantizations=["Q4_K_M", "Q4_0"],
        estimated_memory_gb="~0.8-2 GB RAM",
        execution_mode="cpu",
        gpu_acceleration_available=gpu_accel,
        cpu_inference_practical=False,
        max_context_hint="2k-4k",
        rationale=f"Constrained system memory ({ram_gb:.1f} GB RAM).",
        warnings=warnings,
    )


def _detect_runtime(warnings: list[str]) -> RuntimeInfo:
    python_version = platform.python_version()
    ollama_path = shutil.which("ollama")
    ollama_installed = ollama_path is not None
    ollama_version: str | None = None

    if ollama_installed:
        output = _run_probe(["ollama", "--version"])
        if output:
            match = re.search(
                r"(?:client version is|ollama version is)\s*([0-9]+(?:\.[0-9]+)+)",
                output,
                re.IGNORECASE,
            )
            if match:
                ollama_version = match.group(1)
        else:
            warnings.append("Ollama binary found on PATH, but `ollama --version` probe failed.")

    return RuntimeInfo(
        python_version=python_version,
        python_executable=sys.executable,
        ollama_installed=ollama_installed,
        ollama_version=ollama_version,
    )


def profile_hardware(disk_path: Path | None = None) -> HardwareProfile:
    """Profile OS, CPU, RAM, disk, accelerators, and GPUs without starting any model."""
    warnings: list[str] = []
    target_path = disk_path or Path.cwd()

    os_info = _detect_os(warnings)
    runtime_info = _detect_runtime(warnings)
    cpu_info = _detect_cpu(warnings)
    memory_info = _detect_memory(warnings)
    disk_info = _detect_disk(target_path, warnings)
    accelerators, gpus = _detect_accelerators_and_gpus(os_info, warnings)
    recommendation = recommend_model_tiers(memory_info, disk_info, accelerators, gpus)

    return HardwareProfile(
        os=os_info,
        runtime=runtime_info,
        cpu=cpu_info,
        memory=memory_info,
        disk=disk_info,
        accelerators=accelerators,
        gpus=gpus,
        detection_warnings=warnings,
        recommendation=recommendation,
    )
