"""Tests for the hardware profiler and `code-ai doctor` CLI command."""

from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from backend.cli import app
from backend.modules.hardware.profiler import (
    AcceleratorInfo,
    DiskInfo,
    GpuInfo,
    HardwareProfile,
    MemoryInfo,
    profile_hardware,
    recommend_model_tiers,
)


def _mock_no_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("backend.modules.hardware.profiler.shutil.which", lambda _cmd: None)


def test_profile_hardware_with_mocked_nvidia_gpu(monkeypatch: pytest.MonkeyPatch) -> None:
    """NVIDIA CUDA GPU with 24 GB VRAM recommends gpu-xl without hardcoding."""
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.system", lambda: "Linux")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.release", lambda: "6.8")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.version", lambda: "#1")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.machine", lambda: "x86_64")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.processor", lambda: "AMD Ryzen")
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.cpu_count",
        lambda logical=True: 16 if logical else 8,
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.virtual_memory",
        lambda: SimpleNamespace(total=32 * 1024**3, available=24 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=500 * 1024**3, free=120 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: f"/usr/bin/{cmd}" if cmd == "nvidia-smi" else None,
    )

    def fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        if "--query-gpu=name,memory.total,memory.free,driver_version" in cmd:
            return subprocess.CompletedProcess(
                cmd, 0, stdout="NVIDIA GeForce RTX 4090, 24576, 23000, 550.54\n", stderr=""
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="CUDA Version: 12.4\n", stderr="")

    monkeypatch.setattr("backend.modules.hardware.profiler.subprocess.run", fake_run)

    profile = profile_hardware()
    assert profile.accelerators.cuda_available is True
    assert profile.accelerators.cuda_version == "12.4"
    assert profile.accelerators.rocm_available is False
    assert profile.accelerators.metal_available is False
    assert len(profile.gpus) == 1
    assert profile.gpus[0].name == "NVIDIA GeForce RTX 4090"
    assert profile.gpus[0].vram_total_mb == 24576
    assert profile.recommendation.tier == "gpu-xl"
    assert profile.recommendation.execution_mode == "gpu"
    assert "14B" in profile.recommendation.recommended_parameter_sizes


def test_profile_hardware_no_gpu_uses_cpu_ram(monkeypatch: pytest.MonkeyPatch) -> None:
    """CPU-only systems fall back to RAM-based tiers with explicit note."""
    _mock_no_tools(monkeypatch)
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.system", lambda: "Windows")
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.virtual_memory",
        lambda: SimpleNamespace(total=16 * 1024**3, available=10 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=256 * 1024**3, free=80 * 1024**3),
    )

    profile = profile_hardware()
    assert profile.gpus == []
    assert profile.accelerators.cuda_available is False
    assert profile.accelerators.rocm_available is False
    assert profile.accelerators.metal_available is False
    assert profile.recommendation.tier == "cpu-medium"
    assert profile.recommendation.execution_mode == "cpu"


def test_profile_hardware_rocm_gpu(monkeypatch: pytest.MonkeyPatch) -> None:
    """ROCm JSON output populates AMD GPU and VRAM size."""
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.system", lambda: "Linux")
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.virtual_memory",
        lambda: SimpleNamespace(total=32 * 1024**3, available=20 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=500 * 1024**3, free=100 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: "/usr/bin/rocm-smi" if cmd == "rocm-smi" else None,
    )
    rocm_payload = {
        "card0": {
            "Card series": "AMD Radeon RX 7900 XT",
            "VRAM Total Memory (B)": str(20 * 1024**3),
            "VRAM Total Used Memory (B)": str(2 * 1024**3),
        }
    }
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.subprocess.run",
        lambda cmd, **_kw: subprocess.CompletedProcess(
            cmd, 0, stdout=json.dumps(rocm_payload), stderr=""
        ),
    )

    profile = profile_hardware()
    assert profile.accelerators.rocm_available is True
    assert len(profile.gpus) == 1
    assert profile.gpus[0].backend == "rocm"
    assert profile.gpus[0].vram_total_mb == 20480
    assert profile.recommendation.tier == "gpu-large"


def test_profile_hardware_apple_metal_unified_memory(monkeypatch: pytest.MonkeyPatch) -> None:
    """macOS Apple Silicon uses unified memory tiers without fabricating dedicated VRAM."""
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.system", lambda: "Darwin")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.machine", lambda: "arm64")
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.virtual_memory",
        lambda: SimpleNamespace(total=16 * 1024**3, available=12 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=500 * 1024**3, free=100 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: "/usr/sbin/system_profiler" if cmd == "system_profiler" else None,
    )
    metal_payload = {
        "SPDisplaysDataType": [
            {
                "sppci_model": "Apple M2 Pro",
                "spdisplays_mtlgpufamilysupport": "spdisplays_metal3",
            }
        ]
    }
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.subprocess.run",
        lambda cmd, **_kw: subprocess.CompletedProcess(
            cmd, 0, stdout=json.dumps(metal_payload), stderr=""
        ),
    )

    profile = profile_hardware()
    assert profile.accelerators.metal_available is True
    assert profile.gpus[0].unified_memory is True
    assert profile.gpus[0].vram_total_mb is None
    assert profile.recommendation.tier == "metal-medium"
    assert profile.recommendation.execution_mode == "gpu"


def test_profile_hardware_fails_gracefully_when_probes_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Detection errors and probe timeouts return a valid profile with warnings."""

    def raise_os_error(*_args: object, **_kwargs: object) -> object:
        raise OSError("telemetry blocked")

    monkeypatch.setattr("backend.modules.hardware.profiler.psutil.cpu_count", raise_os_error)
    monkeypatch.setattr("backend.modules.hardware.profiler.psutil.virtual_memory", raise_os_error)
    monkeypatch.setattr("backend.modules.hardware.profiler.shutil.disk_usage", raise_os_error)
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: "/usr/bin/nvidia-smi" if cmd == "nvidia-smi" else None,
    )

    def timeout_probe(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=3.0)

    monkeypatch.setattr("backend.modules.hardware.profiler.subprocess.run", timeout_probe)

    profile = profile_hardware()
    assert isinstance(profile, HardwareProfile)
    assert profile.memory.total_mb is None
    assert profile.disk.free_gb is None
    assert profile.recommendation.tier == "unknown"
    assert len(profile.detection_warnings) >= 3
    assert profile.recommendation.warnings


def test_recommend_model_tiers_small_gpu_and_low_disk() -> None:
    """4 GB VRAM chooses hybrid gpu-small and flags low free disk space."""
    rec = recommend_model_tiers(
        memory=MemoryInfo(total_mb=16384, available_mb=8192),
        disk=DiskInfo(path=".", total_gb=100.0, free_gb=8.5),
        accelerators=AcceleratorInfo(cuda_available=True),
        gpus=[
            GpuInfo(
                name="GTX 1650",
                vendor="nvidia",
                backend="cuda",
                vram_total_mb=4096,
                vram_free_mb=3500,
            )
        ],
    )
    assert rec.tier == "gpu-small"
    assert rec.execution_mode == "hybrid"
    assert any("Low free disk space" in warning for warning in rec.warnings)


def test_profile_hardware_partial_failure_and_cuda_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Partial RAM failure and failing nvidia-smi still collect OS, CPU, and disk."""

    def fail_vm() -> object:
        raise OSError("memory telemetry unavailable")

    monkeypatch.setattr("backend.modules.hardware.profiler.platform.system", lambda: "Linux")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.processor", lambda: "x86_64")
    monkeypatch.setattr("backend.modules.hardware.profiler.psutil.virtual_memory", fail_vm)
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=300 * 1024**3, free=100 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: "/usr/bin/nvidia-smi" if cmd == "nvidia-smi" else None,
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.subprocess.run",
        lambda cmd, **_kw: subprocess.CompletedProcess(
            cmd, 1, stdout="", stderr="NVIDIA-SMI has failed"
        ),
    )

    profile = profile_hardware()
    assert profile.os.system == "Linux"
    assert profile.disk.free_gb == 100.0
    assert profile.memory.total_mb is None
    assert profile.accelerators.cuda_available is False
    assert profile.gpus == []
    assert profile.recommendation.tier == "unknown"
    assert profile.recommendation.gpu_acceleration_available is False
    assert any("Memory detection failed" in w for w in profile.detection_warnings)


def test_profile_hardware_missing_optional_fields_and_multiple_gpus(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Multiple GPUs and missing optional CPU/VRAM fields are parsed cleanly."""
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.system", lambda: "Linux")
    monkeypatch.setattr("backend.modules.hardware.profiler.platform.processor", lambda: "")
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.cpu_count",
        lambda logical=True: 8 if logical else None,
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.virtual_memory",
        lambda: SimpleNamespace(total=32 * 1024**3, available=20 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=500 * 1024**3, free=200 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: "/usr/bin/nvidia-smi" if cmd == "nvidia-smi" else None,
    )

    def fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        if "--query-gpu=name,memory.total,memory.free,driver_version" in cmd:
            return subprocess.CompletedProcess(
                cmd,
                0,
                stdout=("NVIDIA RTX 4070, 12288, 11000, 550.54\nNVIDIA T4, [N/A], [N/A], 550.54\n"),
                stderr="",
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr("backend.modules.hardware.profiler.subprocess.run", fake_run)

    profile = profile_hardware()
    assert profile.cpu.model is None
    assert profile.cpu.physical_cores is None
    assert profile.cpu.logical_cores == 8
    assert len(profile.gpus) == 2
    assert profile.gpus[0].vram_total_mb == 12288
    assert profile.gpus[1].vram_total_mb is None
    assert profile.accelerators.cuda_available is True
    assert profile.accelerators.cuda_version is None
    assert profile.recommendation.tier == "gpu-large"
    assert profile.recommendation.gpu_acceleration_available is True
    assert profile.recommendation.cpu_inference_practical is True


def test_cli_doctor_prints_report_and_json(monkeypatch: pytest.MonkeyPatch) -> None:
    """`code-ai doctor` outputs readable diagnostics and valid JSON with `--json`."""
    _mock_no_tools(monkeypatch)
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.psutil.virtual_memory",
        lambda: SimpleNamespace(total=8 * 1024**3, available=4 * 1024**3),
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.disk_usage",
        lambda _p: SimpleNamespace(total=200 * 1024**3, free=50 * 1024**3),
    )

    runner = CliRunner()
    text_result = runner.invoke(app, ["doctor"])
    assert text_result.exit_code == 0
    assert "CODE AI SYSTEM DIAGNOSTICS" in text_result.stdout
    assert "Python:" in text_result.stdout
    assert "Ollama CLI:" in text_result.stdout
    assert "LOCAL MODEL RECOMMENDATIONS" in text_result.stdout
    assert "WARNINGS" in text_result.stdout
    assert "Ollama CLI is not installed on PATH." in text_result.stdout
    assert "Estimated memory required:" in text_result.stdout
    assert "GPU acceleration available: no" in text_result.stdout
    assert "CPU inference practical:    yes" in text_result.stdout
    assert "do not guarantee a model will fit" in text_result.stdout
    assert "cpu-small" in text_result.stdout

    json_result = runner.invoke(app, ["doctor", "--json"])
    assert json_result.exit_code == 0
    parsed = json.loads(json_result.stdout)
    assert parsed["recommendation"]["tier"] == "cpu-small"
    assert parsed["recommendation"]["estimated_memory_gb"] == "~1.5-3 GB RAM"
    assert parsed["runtime"]["ollama_installed"] is False


def test_profile_hardware_detects_ollama_cli_when_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Installed Ollama CLI is detected with version without starting a server."""
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.shutil.which",
        lambda cmd: "/usr/bin/ollama" if cmd == "ollama" else None,
    )
    monkeypatch.setattr(
        "backend.modules.hardware.profiler.subprocess.run",
        lambda cmd, **_kw: subprocess.CompletedProcess(
            cmd,
            0,
            stdout="Warning: could not connect to a running Ollama instance\n"
            "Warning: client version is 0.20.4\n",
            stderr="",
        ),
    )

    profile = profile_hardware()
    assert profile.runtime.python_version
    assert profile.runtime.ollama_installed is True
    assert profile.runtime.ollama_version == "0.20.4"
