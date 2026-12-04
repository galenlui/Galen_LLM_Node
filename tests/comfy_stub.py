"""Load the plugin outside ComfyUI by stubbing the two ComfyUI modules it needs.

Paths are derived from this file, so the tests work wherever ComfyUI is installed:
this folder is ComfyUI/custom_nodes/Galen_LLM_Node/tests.
"""
import importlib
import importlib.util
import json
import sys
import types
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS_DIR.parent
COMFY_ROOT = PLUGIN_ROOT.parent.parent
MODELS_DIR = COMFY_ROOT / "models"

PACKAGE_NAME = "galen_llm_node"


def install_folder_paths_stub(models_dir=None):
    root = Path(models_dir or MODELS_DIR)
    module = types.ModuleType("folder_paths")
    module.models_dir = str(root)
    module.folder_names_and_paths = {}

    def get_filename_list(folder):
        directories, extensions = module.folder_names_and_paths[folder]
        names = []
        for directory in directories:
            base = Path(directory)
            if not base.is_dir():
                continue
            for path in base.rglob("*"):
                if path.is_file() and path.suffix.lower() in extensions:
                    names.append(str(path.relative_to(base)).replace("\\", "/"))
        return sorted(names)

    def get_full_path(folder, name):
        directories, _ = module.folder_names_and_paths[folder]
        for directory in directories:
            candidate = Path(directory) / name
            if candidate.is_file():
                return str(candidate)
        return None

    module.get_filename_list = get_filename_list
    module.get_full_path = get_full_path
    sys.modules["folder_paths"] = module
    return module


def install_comfy_stub():
    comfy = types.ModuleType("comfy")
    model_management = types.ModuleType("comfy.model_management")
    model_management.processing_interrupted = lambda: False
    model_management.throw_exception_if_processing_interrupted = lambda: None
    comfy.model_management = model_management
    sys.modules["comfy"] = comfy
    sys.modules["comfy.model_management"] = model_management


def load_plugin():
    """Import the package the way ComfyUI does, so relative imports resolve."""
    install_folder_paths_stub()
    install_comfy_stub()
    spec = importlib.util.spec_from_file_location(
        PACKAGE_NAME,
        PLUGIN_ROOT / "__init__.py",
        submodule_search_locations=[str(PLUGIN_ROOT)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[PACKAGE_NAME] = module
    spec.loader.exec_module(module)
    return module


def module_of(package, name):
    return importlib.import_module(f"{package.__name__}.{name}")


def llm_dir():
    models_llm = MODELS_DIR / "LLM"
    if not models_llm.is_dir():
        return None
    return models_llm


def find_gguf_pair():
    """Smallest (model, mmproj) pair under models/LLM, or (None, None)."""
    models_llm = llm_dir()
    if models_llm is None:
        return None, None

    def relative(path):
        return str(path.relative_to(models_llm)).replace("\\", "/")

    candidates = []
    for path in models_llm.rglob("*.gguf"):
        if "mmproj" in path.name.lower():
            continue
        siblings = [s for s in path.parent.glob("*.gguf") if "mmproj" in s.name.lower()]
        if not siblings:
            continue
        mmproj = min(siblings, key=lambda p: p.stat().st_size)
        candidates.append((path.stat().st_size + mmproj.stat().st_size, relative(path), relative(mmproj)))
    if not candidates:
        return None, None
    _, model, mmproj = min(candidates)
    return model, mmproj


def configured_llama_dir():
    """The llama.cpp folder this machine put in llama_setup.json, or None."""
    config = PLUGIN_ROOT / "llama_setup.json"
    if not config.is_file():
        return None
    try:
        raw = json.loads(config.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    folder = str(raw.get("llama_dir") or "").strip()
    return Path(folder) if folder else None
