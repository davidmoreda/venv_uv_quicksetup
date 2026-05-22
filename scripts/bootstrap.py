# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml>=6.0",
#   "rich>=13.9",
#   "tomlkit>=0.13",
# ]
# ///
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import tomlkit
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.table import Table


console = Console()
PROJECT_ROOT = Path(__file__).resolve().parents[1]

ALLOWED_PLATFORMS = {"auto", "wsl", "linux", "windows", "mac"}
ALLOWED_EXTRAS = {"vision", "ml", "notebook"}
ALLOWED_TORCH = {"auto", "cpu", "cu126", "cu128", "cu129", "skip"}
TORCH_PACKAGES = ("torch", "torchvision", "torchaudio")
TORCH_INDEX = {
    "cpu":   "https://download.pytorch.org/whl/cpu",
    "cu126": "https://download.pytorch.org/whl/cu126",
    "cu128": "https://download.pytorch.org/whl/cu128",
    "cu129": "https://download.pytorch.org/whl/cu129",
}


@dataclass(frozen=True)
class EnvironmentConfig:
    platform_name: str
    python: str
    extras: list[str]
    torch: str


@dataclass(frozen=True)
class JupyterConfig:
    install_kernel: bool
    kernel_name: str
    display_name: str


@dataclass(frozen=True)
class BootstrapConfig:
    environment: EnvironmentConfig
    jupyter: JupyterConfig


def main() -> int:
    args = parse_args()
    config = load_config(PROJECT_ROOT / args.config)

    detected_platform = detect_platform()
    selected_platform = (
        detected_platform
        if config.environment.platform_name == "auto"
        else config.environment.platform_name
    )

    print_summary(config, selected_platform, detected_platform)
    prepare_torch_pyproject(config.environment.torch)
    run_uv_sync(config.environment)
    install_torch_if_requested(config.environment.torch, config.environment)
    install_kernel_if_requested(config.jupyter)
    print_done(config)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bootstrap this uv-managed AI workbench.")
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to the YAML config file, relative to the repository root.",
    )
    return parser.parse_args()


def load_config(path: Path) -> BootstrapConfig:
    if not path.exists():
        raise SystemExit(f"Config file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        raw = yaml.safe_load(file) or {}

    environment = raw.get("environment") or {}
    jupyter = raw.get("jupyter") or {}

    platform_name = str(environment.get("platform", "auto")).lower()
    python_version = str(environment.get("python", "3.12"))
    extras = list(environment.get("extras", []))
    torch_backend = str(environment.get("torch", "skip")).lower()

    unknown_extras = sorted(set(extras) - ALLOWED_EXTRAS)
    if platform_name not in ALLOWED_PLATFORMS:
        raise SystemExit(f"Invalid environment.platform: {platform_name!r}")
    if unknown_extras:
        raise SystemExit(f"Invalid environment.extras: {', '.join(unknown_extras)}")
    if torch_backend not in ALLOWED_TORCH:
        raise SystemExit(f"Invalid environment.torch: {torch_backend!r}")

    return BootstrapConfig(
        environment=EnvironmentConfig(
            platform_name=platform_name,
            python=python_version,
            extras=extras,
            torch=torch_backend,
        ),
        jupyter=JupyterConfig(
            install_kernel=bool(jupyter.get("install_kernel", True)),
            kernel_name=str(jupyter.get("kernel_name", "theker-ai")),
            display_name=str(jupyter.get("display_name", "THEKER AI Workbench")),
        ),
    )


def detect_platform() -> str:
    system = platform.system().lower()
    release = platform.release().lower()
    version = platform.version().lower()

    if system == "linux" and ("microsoft" in release or "microsoft" in version):
        return "wsl"
    if system == "linux":
        return "linux"
    if system == "windows":
        return "windows"
    if system == "darwin":
        return "mac"
    return system or "unknown"


def detect_torch_backend() -> str:
    if shutil.which("nvidia-smi") is None:
        return "cpu"

    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "cpu"

    driver = result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""
    major = _parse_driver_major(driver)
    is_windows = platform.system().lower() == "windows"
    if major is None:
        return "cu126"
    if major >= 560:
        return "cu128" if is_windows else "cu129"
    if major >= 550:
        return "cu128"
    return "cu126"


def _parse_driver_major(driver_version: str) -> int | None:
    try:
        return int(driver_version.split(".", maxsplit=1)[0])
    except (ValueError, IndexError):
        return None


def print_summary(config: BootstrapConfig, selected_platform: str, detected_platform: str) -> None:
    torch_display = config.environment.torch
    if torch_display == "auto":
        backend = detect_torch_backend()
        torch_display = f"auto → {backend}"

    table = Table(title="Bootstrap configuration")
    table.add_column("Field", style="bold")
    table.add_column("Value")
    table.add_row("Detected platform", detected_platform)
    table.add_row("Selected platform", selected_platform)
    table.add_row("Python", config.environment.python)
    table.add_row("Extras", ", ".join(config.environment.extras) or "(none)")
    table.add_row("PyTorch", torch_display)
    table.add_row("Jupyter kernel", str(config.jupyter.install_kernel))
    console.print(table)


def run_uv_sync(environment: EnvironmentConfig) -> None:
    command = ["uv", "sync", "--python", environment.python]
    for extra in environment.extras:
        command.extend(["--extra", extra])
    console.print(Panel.fit("Syncing project environment with uv", style="cyan"))
    run(command)


def prepare_torch_pyproject(torch_backend: str) -> None:
    backend = torch_backend
    if backend == "skip":
        return
    if backend == "auto":
        backend = detect_torch_backend()
    _write_torch_to_pyproject(backend)


def install_torch_if_requested(torch_backend: str, environment: EnvironmentConfig) -> None:
    backend = torch_backend

    if backend == "skip":
        console.print("[yellow]Skipping PyTorch installation.[/yellow]")
        return

    if backend == "auto":
        backend = detect_torch_backend()
        console.print(f"[dim]GPU detection → backend: [bold]{backend}[/bold][/dim]")

    console.print(Panel.fit(f"Installing PyTorch backend: {backend}", style="cyan"))
    _write_torch_to_pyproject(backend)

    sync_cmd = ["uv", "sync", "--python", environment.python]
    for extra in environment.extras:
        sync_cmd.extend(["--extra", extra])
    for pkg in TORCH_PACKAGES:
        sync_cmd.extend(["--reinstall-package", pkg])
    run(sync_cmd)


def _write_torch_to_pyproject(backend: str) -> None:
    index_name = f"pytorch-{backend}"
    index_url = TORCH_INDEX[backend]
    pyproject_path = PROJECT_ROOT / "pyproject.toml"

    with pyproject_path.open("r", encoding="utf-8") as f:
        doc = tomlkit.load(f)

    # Add torch packages to dependencies without version pins
    deps: list = doc["project"]["dependencies"]  # type: ignore[assignment]
    existing_names = {str(d).split("[")[0].split(">=")[0].split("==")[0].strip() for d in deps}
    for pkg in TORCH_PACKAGES:
        if pkg not in existing_names:
            deps.append(pkg)

    # Ensure [tool.uv] exists
    tool = doc.setdefault("tool", tomlkit.table())
    uv = tool.setdefault("uv", tomlkit.table())

    # Set sources: map each torch package to the named index
    sources = uv.setdefault("sources", tomlkit.table())
    for pkg in TORCH_PACKAGES:
        src = tomlkit.inline_table()
        src.append("index", index_name)
        sources[pkg] = src

    # Replace any existing pytorch index entry, add new one with explicit=true
    existing_indexes = [
        idx for idx in uv.get("index", [])
        if not str(idx.get("name", "")).startswith("pytorch-")
    ]
    new_index = tomlkit.table()
    new_index.add("name", index_name)
    new_index.add("url", index_url)
    new_index.add("explicit", True)
    existing_indexes.append(new_index)

    indexes = tomlkit.aot()
    for idx in existing_indexes:
        indexes.append(idx)
    uv["index"] = indexes

    with pyproject_path.open("w", encoding="utf-8") as f:
        tomlkit.dump(doc, f)

    console.print(f"[dim]pyproject.toml updated → index: {index_name}[/dim]")


def install_kernel_if_requested(jupyter: JupyterConfig) -> None:
    if not jupyter.install_kernel:
        console.print("[yellow]Skipping Jupyter kernel installation.[/yellow]")
        return

    console.print(Panel.fit("Installing Jupyter kernel", style="cyan"))
    run(
        [
            "uv", "run", "python", "-m", "ipykernel", "install",
            "--user",
            "--name", jupyter.kernel_name,
            "--display-name", jupyter.display_name,
        ]
    )


def print_done(config: BootstrapConfig) -> None:
    extras_imports = ["numpy"]
    if "ml" in config.environment.extras:
        extras_imports.extend(["pandas", "sklearn"])
    if "vision" in config.environment.extras:
        extras_imports.append("cv2")

    import_line = "; ".join(f"import {pkg}" for pkg in extras_imports)
    console.print(
        Panel(
            "\n".join(
                [
                    f'uv run python -c "{import_line}; print(\'ok\')"',
                    'uv run python -c "import torch; print(torch.__version__, torch.cuda.is_available())"',
                    "uv run python -m jupyter kernelspec list",
                ]
            ),
            title="Done — quick checks",
            style="green",
        )
    )


def run(command: list[str]) -> None:
    console.print(f"[dim]$ {' '.join(command)}[/dim]")
    try:
        subprocess.run(command, check=True, cwd=PROJECT_ROOT, env=os.environ.copy())
    except FileNotFoundError as exc:
        raise SystemExit("uv is not installed or not on PATH.") from exc
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from exc


if __name__ == "__main__":
    sys.exit(main())
