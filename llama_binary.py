from __future__ import annotations

import fnmatch
import json
import os
import platform
import re
import shutil
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory


# Pinned llama.cpp release. Override with LLM_TEXT_PROCESSOR_LLAMA_TAG, either a
# tag such as "b12948" or "latest" to track the newest published release.
DEFAULT_LLAMA_CPP_RELEASE_TAG = "b12948"
ENV_RELEASE_TAG = "LLM_TEXT_PROCESSOR_LLAMA_TAG"
# Backend override: "cuda", "vulkan" or "auto". Auto prefers CUDA when an NVIDIA
# GPU is present, which keeps existing installs on their current backend.
ENV_BACKEND = "LLM_TEXT_PROCESSOR_BACKEND"
# Point at an llama.cpp folder that is already on this machine (for example the
# engine folder of another local-model app). Nothing is downloaded while it is
# valid, which keeps the plugin folder at a few dozen kilobytes.
# Set it to an empty value in the config file to go back to managed downloads.
ENV_LLAMA_DIR = "LLM_TEXT_PROCESSOR_LLAMA_DIR"
REPO_WEB_URL = "https://github.com/ggml-org/llama.cpp"
RELEASES_API_URL = "https://api.github.com/repos/ggml-org/llama.cpp/releases"
PACKAGE_ROOT = Path(__file__).resolve().parent
CONFIG_FILE = PACKAGE_ROOT / "llama_setup.json"
VENDOR_ROOT = PACKAGE_ROOT / "vendor" / "llama.cpp"
DOWNLOAD_CHUNK_SIZE = 256 * 1024
DOWNLOAD_ATTEMPTS = 3
LOG_PREFIX = "[LLM Text Processor]"
USER_AGENT = "ComfyUI-LLM-text-processor"


@dataclass(frozen=True)
class PlatformSpec:
    key: str
    label: str
    backend: str
    cli_executable: str
    asset_patterns: tuple[str, ...]
    required_files: tuple[str, ...]


@dataclass(frozen=True)
class LlamaCliPaths:
    cli: Path


WINDOWS_CUDA_13 = PlatformSpec(
    key="win-x64-cuda13",
    label="Windows x64 CUDA 13",
    backend="cuda",
    cli_executable="llama-cli.exe",
    asset_patterns=(
        "llama-*-bin-win-cuda-13*-x64.zip",
        "cudart-llama-bin-win-cuda-13*-x64.zip",
    ),
    required_files=(
        "llama-cli.exe",
        "ggml-cuda.dll",
        "cudart64_13.dll",
    ),
)

WINDOWS_VULKAN = PlatformSpec(
    key="win-x64-vulkan",
    label="Windows x64 Vulkan",
    backend="vulkan",
    cli_executable="llama-cli.exe",
    asset_patterns=("llama-*-bin-win-vulkan-x64.zip",),
    required_files=(
        "llama-cli.exe",
        "ggml-vulkan.dll",
    ),
)

SUPPORTED_SPECS: tuple[PlatformSpec, ...] = (WINDOWS_CUDA_13, WINDOWS_VULKAN)

# Tools shipped by the official archives that this node never launches. Each
# pattern also catches the newer "<tool>-impl.dll" helper, so pruning stays
# correct across llama.cpp release layouts. llama-cli.exe, llama-cli-impl.dll,
# llama-common.dll, llama.dll, the ggml tree and mtmd.dll are never matched.
UNUSED_FILE_PATTERNS: tuple[str, ...] = (
    "llama-server*",
    "llama-bench*",
    "llama-batched-bench*",
    "llama-completion*",
    "llama-perplexity*",
    "llama-imatrix*",
    "llama-infill*",
    "llama-diffusion*",
    "llama-save-load-state*",
    "llama-fit-params*",
    "llama-quantize*",
    "llama-gguf*",
    "llama-tokenize*",
    "llama-results*",
    "llama-convert-*",
    "llama-mtmd-*",
    "llama-tts*",
    "llama-gemma*-cli*",
    "llama-llava-cli*",
    "llama-qwen*cli*",
    "llama-minicpmv-cli*",
    "llama-template-analysis*",
    "llama-controlled*",
    "llama-lookahead*",
    "llama-retrieval*",
    "llama-simple*",
    "llama-speculative*",
    "llama-eval*",
    "llama-gen-docs*",
    "llama.exe",
    "rpc-server.exe",
    "ggml-rpc*",
)


def _log(message: str) -> None:
    print(f"{LOG_PREFIX} {message}")


def _log_once(message: str) -> None:
    """Log only the first time, so steady-state runs do not fill the ComfyUI log."""
    if message in _LOGGED:
        return
    _LOGGED.add(message)
    _log(message)


_CONFIG: dict | None = None
_LOGGED: set[str] = set()


def _config() -> dict:
    """Read llama_setup.json once per process.

    The file stores machine-local choices, the main one being a llama.cpp folder
    that already exists on this computer, so the plugin can reuse it instead of
    downloading another gigabyte into vendor/.
    """
    global _CONFIG
    if _CONFIG is not None:
        return _CONFIG
    _CONFIG = {}
    try:
        raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return _CONFIG
    except (OSError, ValueError) as error:
        _log(f"Ignoring {CONFIG_FILE.name}: {error}")
        return _CONFIG
    if isinstance(raw, dict):
        _CONFIG = raw
    else:
        _log(f"Ignoring {CONFIG_FILE.name}: expected a JSON object")
    return _CONFIG


def _setting(env_name: str, config_key: str, default: str = "") -> str:
    """Environment variable wins over llama_setup.json, which wins over defaults."""
    env_value = os.environ.get(env_name, "").strip()
    if env_value:
        return env_value
    value = _config().get(config_key)
    if value is not None and str(value).strip():
        return str(value).strip()
    return default


def _requested_tag() -> str:
    return _setting(ENV_RELEASE_TAG, "tag", DEFAULT_LLAMA_CPP_RELEASE_TAG)


def _requested_backend() -> str:
    backend = _setting(ENV_BACKEND, "backend", "auto").lower()
    if backend in ("", "auto"):
        # Auto only picks which backend is preferred; both can be installed
        # side by side and selected explicitly.
        return "cuda" if shutil.which("nvidia-smi") else "vulkan"
    return backend


def _configured_llama_dir() -> Path | None:
    """Folder of an existing llama.cpp build to use, or None for managed installs.

    An empty LLM_TEXT_PROCESSOR_LLAMA_DIR overrides the config file and forces the
    managed download path, which is how a machine-local override is switched off.
    """
    env_value = os.environ.get(ENV_LLAMA_DIR)
    if env_value is not None:
        raw = env_value.strip()
    else:
        raw = str(_config().get("llama_dir") or "").strip()
    if not raw:
        return None
    return Path(raw).expanduser()


def _spec_for_backend(backend: str) -> PlatformSpec:
    for spec in SUPPORTED_SPECS:
        if spec.backend == backend:
            return spec
    supported = ", ".join(spec.backend for spec in SUPPORTED_SPECS)
    raise RuntimeError(
        f"Unsupported {ENV_BACKEND} value: {backend!r}. Supported backends: {supported}."
    )


def _platform_spec() -> PlatformSpec:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "windows" and machine in {"amd64", "x86_64"}:
        return _spec_for_backend(_requested_backend())
    raise RuntimeError(
        "Automatic llama.cpp binary download currently supports Windows x64 only "
        "(CUDA 13 or Vulkan). Other platforms are intentionally isolated behind the "
        "platform mapping for future support."
    )


def _request(url: str) -> urllib.request.Request:
    headers = {"User-Agent": USER_AGENT}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token.strip()}"
    return urllib.request.Request(url, headers=headers)


def _read_url(url: str, timeout: int = 30) -> bytes:
    with urllib.request.urlopen(_request(url), timeout=timeout) as response:
        return response.read()


def _json_get(url: str) -> dict | list:
    return json.loads(_read_url(url).decode("utf-8"))


def _format_size(num_bytes: float) -> str:
    units = ("B", "KB", "MB", "GB")
    value = float(num_bytes)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def _directory_size(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            try:
                total += item.stat().st_size
            except OSError:
                continue
    return total


def _download(url: str, destination: Path, expected_size: int | None) -> None:
    last_error: Exception | None = None
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        downloaded = 0
        try:
            with urllib.request.urlopen(_request(url), timeout=120) as response:
                total_size = response.headers.get("Content-Length")
                total_size = int(total_size) if total_size is not None else expected_size
                started_at = time.monotonic()
                last_reported_at = started_at

                with destination.open("wb") as handle:
                    while True:
                        chunk = response.read(DOWNLOAD_CHUNK_SIZE)
                        if not chunk:
                            break
                        handle.write(chunk)
                        downloaded += len(chunk)

                        now = time.monotonic()
                        if now - last_reported_at < 1.0:
                            continue

                        elapsed = max(now - started_at, 0.001)
                        speed = downloaded / elapsed
                        if total_size:
                            percent = (downloaded / total_size) * 100
                            _log(
                                f"Downloaded {_format_size(downloaded)} / "
                                f"{_format_size(total_size)} ({percent:.1f}%) at "
                                f"{_format_size(speed)}/s"
                            )
                        else:
                            _log(f"Downloaded {_format_size(downloaded)} at {_format_size(speed)}/s")
                        last_reported_at = now

            # A connection that closes early leaves a truncated archive behind,
            # so the byte count is checked before anything is extracted.
            for target, label in ((total_size, "server"), (expected_size, "release")):
                if target and downloaded != target:
                    raise OSError(
                        f"Truncated download ({label} size): got {_format_size(downloaded)} of "
                        f"{_format_size(target)}"
                    )

            elapsed = max(time.monotonic() - started_at, 0.001)
            speed = downloaded / elapsed
            if total_size:
                _log(
                    f"Finished download: {_format_size(downloaded)} / "
                    f"{_format_size(total_size)} (100.0%) at {_format_size(speed)}/s"
                )
            else:
                _log(f"Finished download: {_format_size(downloaded)} at {_format_size(speed)}/s")
            return
        except Exception as error:  # noqa: BLE001 - retried, re-raised after the last attempt
            last_error = error
            destination.unlink(missing_ok=True)
            if attempt < DOWNLOAD_ATTEMPTS:
                _log(f"Download failed ({error}); retrying ({attempt + 1}/{DOWNLOAD_ATTEMPTS})...")

    raise RuntimeError(f"Download failed after {DOWNLOAD_ATTEMPTS} attempts: {last_error}")


def _matching_asset(assets: list[dict], pattern: str) -> dict:
    matches = [
        asset for asset in assets
        if fnmatch.fnmatch(str(asset.get("name", "")).lower(), pattern.lower())
    ]
    if not matches:
        raise RuntimeError(f"Could not find llama.cpp release asset matching: {pattern}")
    return sorted(matches, key=lambda item: item.get("name", ""))[0]


def _select_assets(release: dict, spec: PlatformSpec) -> list[dict]:
    assets = release.get("assets", [])
    selected = []
    used_names = set()

    # Match explicit release asset names so a future platform can add patterns
    # without changing the download/extract pipeline.
    for pattern in spec.asset_patterns:
        asset = _matching_asset(assets, pattern)
        if asset["name"] not in used_names:
            selected.append(asset)
            used_names.add(asset["name"])
    return selected


def _release_from_html(tag: str, spec: PlatformSpec) -> dict:
    """Read the release asset list from github.com when the API is unavailable.

    GitHub's release pages fetch their asset list from this fragment URL, which
    is plain HTML and is not subject to the REST API rate limit.
    """
    url = f"{REPO_WEB_URL}/releases/expanded_assets/{tag}"
    html = _read_url(url).decode("utf-8", errors="replace")
    prefix = "/ggml-org/llama.cpp/releases/download/"
    assets = []
    for match in re.finditer(rf'href="[^"]*{re.escape(prefix)}([^"]+\.zip)"', html):
        name = match.group(1).split("/")[-1]
        assets.append(
            {
                "name": name,
                "size": None,
                "browser_download_url": f"{REPO_WEB_URL}/releases/download/{tag}/{name}",
            }
        )
    if not assets:
        raise RuntimeError(f"No downloadable assets found on the llama.cpp {tag} release page")
    _select_assets({"tag_name": tag, "assets": assets}, spec)
    return {"tag_name": tag, "assets": assets}


def _latest_tag_from_html() -> str:
    html = _read_url(f"{REPO_WEB_URL}/releases/latest").decode("utf-8", errors="replace")
    match = re.search(r'/releases/tag/([A-Za-z0-9._-]+)', html)
    if not match:
        raise RuntimeError("Could not determine the latest llama.cpp release from github.com")
    return match.group(1)


def _fetch_release(tag: str, spec: PlatformSpec) -> dict:
    """Load one release, preferring the API and falling back to the web pages.

    Unauthenticated API calls are rate limited per IP, which would otherwise
    make the first run of the day fail on shared or corporate networks.
    """
    if tag == "latest":
        try:
            payload = _json_get(f"{RELEASES_API_URL}?per_page=20")
        except (urllib.error.URLError, OSError, ValueError) as error:
            _log(f"llama.cpp release API unavailable ({error}); using the GitHub release page")
            return _release_from_html(_latest_tag_from_html(), spec)

        # The newest listed release that actually carries this platform's
        # binaries; llama.cpp also publishes metadata-only tags.
        if isinstance(payload, list):
            for release in payload:
                try:
                    _select_assets(release, spec)
                except RuntimeError:
                    continue
                return release
        raise RuntimeError("No recent llama.cpp release provides binaries for this platform")

    try:
        release = _json_get(f"{RELEASES_API_URL}/tags/{tag}")
        _select_assets(release, spec)
        return release
    except RuntimeError:
        raise
    except (urllib.error.URLError, OSError, ValueError) as error:
        _log(f"llama.cpp release API unavailable ({error}); using the GitHub release page")
        return _release_from_html(tag, spec)


def _version_key(tag: str) -> tuple[int, ...]:
    # "b12948" and "v1.1.0" both reduce to their numeric parts, so release
    # folders sort by real version order instead of string order.
    groups = re.findall(r"\d+", str(tag))
    return tuple(int(group) for group in groups) or (-1,)


def _find_file(install_dir: Path, name: str) -> Path | None:
    for path in install_dir.rglob(name):
        if path.is_file():
            return path
    return None


def _find_cli_paths(install_dir: Path, spec: PlatformSpec) -> LlamaCliPaths | None:
    cli = _find_file(install_dir, spec.cli_executable)
    if cli is None:
        return None
    return LlamaCliPaths(cli=cli)


def _missing_required_files(install_dir: Path, spec: PlatformSpec) -> list[str]:
    return [name for name in spec.required_files if _find_file(install_dir, name) is None]


def _is_complete_install(install_dir: Path, spec: PlatformSpec) -> bool:
    if _find_cli_paths(install_dir, spec) is None:
        return False
    return not _missing_required_files(install_dir, spec)


def _install_dir_for(spec: PlatformSpec, tag: str) -> Path:
    return VENDOR_ROOT / tag / spec.key


def _paths_or_error(install_dir: Path, spec: PlatformSpec) -> LlamaCliPaths:
    if not _is_complete_install(install_dir, spec):
        missing = _missing_required_files(install_dir, spec)
        if missing:
            raise RuntimeError(
                f"llama.cpp install is incomplete; missing: {', '.join(missing)} ({install_dir})"
            )
        raise RuntimeError(
            f"Could not find {spec.cli_executable} in {install_dir}"
        )
    paths = _find_cli_paths(install_dir, spec)
    if paths is None:
        raise RuntimeError(f"Completed install has no CLI executable: {install_dir}")
    return paths


def _installed_install_dir(spec: PlatformSpec, tag: str) -> Path | None:
    """Return a usable install folder for the requested tag, without any network call."""
    if not VENDOR_ROOT.exists():
        return None
    if tag != "latest":
        install_dir = _install_dir_for(spec, tag)
        return install_dir if _is_complete_install(install_dir, spec) else None

    candidates = sorted(
        VENDOR_ROOT.glob(f"*/{spec.key}"),
        key=lambda path: _version_key(path.parent.name),
        reverse=True,
    )
    for install_dir in candidates:
        if _is_complete_install(install_dir, spec):
            return install_dir
    return None


def _fallback_install(preferred: PlatformSpec) -> LlamaCliPaths | None:
    """Use another already-installed backend instead of failing the run."""
    for spec in SUPPORTED_SPECS:
        if spec.key == preferred.key:
            continue
        install_dir = _installed_install_dir(spec, _requested_tag())
        if install_dir is None:
            continue
        _log(
            f"Falling back to the already downloaded {spec.label} build in "
            f"{install_dir}"
        )
        return _find_cli_paths(install_dir, spec)
    return None


def _prune_unused_files(install_dir: Path) -> None:
    """Drop release tools this node never runs, keeping llama-cli and its DLLs."""
    removed = 0
    removed_bytes = 0
    for path in sorted(install_dir.rglob("*")):
        if not path.is_file():
            continue
        name = path.name.lower()
        if not any(fnmatch.fnmatch(name, pattern.lower()) for pattern in UNUSED_FILE_PATTERNS):
            continue
        try:
            size = path.stat().st_size
            path.unlink()
        except OSError:
            continue
        removed += 1
        removed_bytes += size
    if removed:
        _log(
            f"Removed {removed} unused llama.cpp files ({_format_size(removed_bytes)}) "
            f"to keep the plugin folder small"
        )


def _remove_stale_installs(keep: Path) -> None:
    """Delete other llama.cpp versions and interrupted download folders."""
    if not VENDOR_ROOT.exists():
        return
    keep_tag = keep.parent.resolve()
    for candidate in sorted(VENDOR_ROOT.iterdir()):
        if not candidate.is_dir():
            continue
        stale = candidate.name.startswith(("_dl", "llm-text-processor-download"))
        if candidate.resolve() == keep_tag and not stale:
            continue
        size = _directory_size(candidate)
        try:
            shutil.rmtree(candidate)
        except OSError as error:
            _log(f"Could not remove stale folder {candidate.name}: {error}")
            continue
        _log(
            f"Deleted older llama.cpp files: {candidate.name} "
            f"({_format_size(size)} of disk kept free)"
        )


def _asset_marker(install_dir: Path, asset_name: str) -> Path:
    return install_dir / f".installed-{asset_name}.json"


def _asset_already_installed(install_dir: Path, asset_name: str) -> bool:
    """True when a previous run extracted this archive and its files are intact.

    The CUDA archive pair is close to a gigabyte, so an interrupted run should
    only fetch the asset that is actually missing.
    """
    marker = _asset_marker(install_dir, asset_name)
    if not marker.is_file():
        return False
    try:
        recorded = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    files = recorded.get("files") if isinstance(recorded, dict) else None
    if not files:
        return False
    return all((install_dir / str(name)).is_file() for name in files)


def _extract_assets(assets: list[dict], install_dir: Path) -> None:
    with TemporaryDirectory(prefix="llm-text-processor-download-") as temp:
        temp_dir = Path(temp)
        for asset in assets:
            asset_name = str(asset["name"])
            if _asset_already_installed(install_dir, asset_name):
                _log(f"{asset_name} is already installed; skipping its download")
                continue

            archive_path = temp_dir / asset_name
            raw_size = asset.get("size")
            expected_size = int(raw_size) if raw_size else None
            _log(f"Downloading {asset_name}...")
            _download(asset["browser_download_url"], archive_path, expected_size)
            try:
                with zipfile.ZipFile(archive_path) as archive:
                    archive.extractall(install_dir)
                    extracted = [info.filename for info in archive.infolist() if not info.is_dir()]
            except zipfile.BadZipFile as error:
                raise RuntimeError(
                    f"Downloaded archive is corrupted: {asset_name} ({error})"
                ) from error

            _asset_marker(install_dir, asset_name).write_text(
                json.dumps({"asset": asset_name, "files": extracted}),
                encoding="utf-8",
            )
            archive_path.unlink(missing_ok=True)


def _install_backend(spec: PlatformSpec, tag: str) -> LlamaCliPaths:
    release = _fetch_release(tag, spec)
    tag = release.get("tag_name") or tag
    install_dir = _install_dir_for(spec, tag)

    if not _is_complete_install(install_dir, spec):
        assets = _select_assets(release, spec)
        install_dir.mkdir(parents=True, exist_ok=True)
        _extract_assets(assets, install_dir)

    paths = _paths_or_error(install_dir, spec)
    _prune_unused_files(install_dir)
    _remove_stale_installs(install_dir)
    _log(f"Using {spec.label} llama.cpp build {tag}: {paths.cli}")
    return paths


CUSTOM_CLI_NAMES = ("llama-cli.exe", "llama-cli")
CUSTOM_BACKEND_PREFIXES = (
    "ggml-cuda",
    "ggml-vulkan",
    "ggml-sycl",
    "ggml-hip",
    "ggml-rocm",
    "ggml-metal",
    "ggml-opencl",
    "ggml-cpu",
    "libggml-cpu",
)


def _validate_cli_file(cli: Path) -> LlamaCliPaths | None:
    """Accept a llama-cli executable that has a ggml backend library beside it."""
    if cli.name.lower() not in CUSTOM_CLI_NAMES:
        return None
    backend_dlls = sorted(
        path.name
        for path in cli.parent.iterdir()
        if path.is_file() and path.name.lower().startswith(CUSTOM_BACKEND_PREFIXES)
    )
    if not backend_dlls:
        _log(f"{cli} has no ggml backend library next to it; the folder is not usable")
        return None

    if _find_file(cli.parent, "mtmd.dll") is None and _find_file(cli.parent, "libmtmd*") is None:
        _log_once(
            f"{cli.parent} has no mtmd library, so image inputs may not work with this "
            "llama.cpp build"
        )
    return LlamaCliPaths(cli=cli)


def _custom_cli_paths(llama_dir: Path) -> LlamaCliPaths | None:
    """Validate a llama.cpp folder that already exists on this machine.

    Only a local check is done here, so pointing the node at an existing build
    costs no bandwidth and no start-up delay.
    """
    if not llama_dir.is_dir():
        return None

    for name in CUSTOM_CLI_NAMES:
        cli = _find_file(llama_dir, name)
        if cli is not None:
            return _validate_cli_file(cli)

    _log(f"{llama_dir} has no llama-cli executable")
    return None


def _cli_from_given_path(value: str) -> LlamaCliPaths:
    """Resolve a path typed into a node widget: a folder or the executable itself.

    A path given on the node is explicit, so an unusable one raises instead of
    quietly downloading a different build.
    """
    text = str(value or "").strip().strip('"').strip("'")
    target = Path(text).expanduser()
    paths = _validate_cli_file(target) if target.is_file() else _custom_cli_paths(target)
    if paths is None:
        raise RuntimeError(
            f"无效的 llama.cpp 路径 / invalid llama.cpp path: {text}. "
            "填入包含 llama-cli.exe 的文件夹，或直接填 llama-cli.exe 的完整路径 "
            "(fill the folder that contains llama-cli.exe, or the full path to it)."
        )
    return paths


def suggested_llama_dir() -> str:
    """Folder path a node widget can pre-fill with the local build, or ""."""
    custom_dir = _configured_llama_dir()
    if custom_dir is None:
        return ""
    paths = _custom_cli_paths(custom_dir)
    return str(paths.cli.parent) if paths is not None else ""


def ensure_llama_cli_paths(llama_dir: str | None = None) -> LlamaCliPaths:
    if llama_dir is not None and str(llama_dir).strip():
        paths = _cli_from_given_path(llama_dir)
        _log_once(f"Using the llama.cpp build selected on the node: {paths.cli}")
        return paths

    custom_dir = _configured_llama_dir()
    if custom_dir is not None:
        paths = _custom_cli_paths(custom_dir)
        if paths is not None:
            _log_once(f"Using the llama.cpp build already on this machine: {paths.cli}")
            return paths
        _log(
            f"The configured llama.cpp folder is not usable ({custom_dir}); falling back to "
            "the managed vendor install"
        )

    spec = _platform_spec()
    tag = _requested_tag()

    install_dir = _installed_install_dir(spec, tag)
    if install_dir is not None:
        _remove_stale_installs(install_dir)
        return _paths_or_error(install_dir, spec)

    try:
        return _install_backend(spec, tag)
    except (urllib.error.URLError, OSError, RuntimeError, zipfile.BadZipFile) as error:
        # A blocked GitHub request or a missing GPU runtime should not stop a
        # workflow that already has another working backend vendored locally.
        fallback = _fallback_install(spec)
        if fallback is None:
            raise
        _log(f"Could not set up {spec.label} build {tag}: {error}")
        return fallback
