from __future__ import annotations

import os
from pathlib import Path

import folder_paths


LLM_FOLDER = "llm_text_processor_models"
PROMPT_FOLDER = "llm_text_processor_prompts"
NO_SYSTEM_PROMPT = "none"
NO_MMPROJ = "none"
NO_MODELS_FOUND = "No GGUF models found"


def llm_root() -> Path:
    return Path(folder_paths.models_dir) / "LLM"


def prompt_root() -> Path:
    return llm_root() / "prompts"


def register_folders() -> None:
    llm_dir = llm_root()
    prompts_dir = prompt_root()

    # ComfyUI's add_model_folder_path cannot set extensions for a new key, so we
    # register the custom keys directly with the same tuple shape ComfyUI uses.
    llm_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir.mkdir(parents=True, exist_ok=True)
    folder_paths.folder_names_and_paths[LLM_FOLDER] = ([str(llm_dir)], {".gguf"})
    folder_paths.folder_names_and_paths[PROMPT_FOLDER] = ([str(prompts_dir)], {".txt"})


def model_options() -> list[str]:
    files = folder_paths.get_filename_list(LLM_FOLDER)
    models = [name for name in files if "mmproj" not in Path(name).name.lower()]
    return models or [NO_MODELS_FOUND]


def mmproj_options() -> list[str]:
    files = folder_paths.get_filename_list(LLM_FOLDER)
    mmproj = [name for name in files if "mmproj" in Path(name).name.lower()]
    return [NO_MMPROJ] + mmproj


def system_prompt_options() -> list[str]:
    files = folder_paths.get_filename_list(PROMPT_FOLDER)
    top_level_files = [name for name in files if os.sep not in name and "/" not in name]
    return [NO_SYSTEM_PROMPT] + top_level_files


def full_model_path(name: str) -> Path:
    if name == NO_MODELS_FOUND:
        raise FileNotFoundError(
            f"No GGUF model files were found in {llm_root()}. Place a .gguf model there and refresh ComfyUI."
        )
    path = folder_paths.get_full_path(LLM_FOLDER, name)
    if path is None:
        raise FileNotFoundError(f"GGUF model not found: {name}")
    return Path(path)


def full_mmproj_path(name: str) -> Path | None:
    if name == NO_MMPROJ:
        return None
    path = folder_paths.get_full_path(LLM_FOLDER, name)
    if path is None:
        raise FileNotFoundError(f"mmproj GGUF file not found: {name}")
    return Path(path)


def full_system_prompt_path(name: str) -> Path | None:
    if name == NO_SYSTEM_PROMPT:
        return None
    path = folder_paths.get_full_path(PROMPT_FOLDER, name)
    if path is None:
        raise FileNotFoundError(f"System prompt preset not found: {name}")
    return Path(path)


def is_system_prompt_preset_name(value: str) -> bool:
    """True when the text is exactly one of the preset file names."""
    name = str(value or "").strip()
    if not name or name == NO_SYSTEM_PROMPT:
        return False
    return name in set(system_prompt_options())


def system_prompt_text_for(name: str) -> str:
    path = full_system_prompt_path(name)
    if path is None:
        return ""
    return path.read_text(encoding="utf-8", errors="replace").strip()


def resolve_system_prompt(text: str | None, preset: str | None) -> str | None:
    """Work out the system prompt text to send, or None for no system prompt.

    Text typed on the node, or linked in from a text/String node, wins over the
    preset dropdown. A value that is exactly a preset file name is still loaded
    as a preset, so graphs saved before the text input existed keep working.
    """
    inline = str(text or "").strip()
    preset_name = str(preset or NO_SYSTEM_PROMPT).strip()

    if inline and inline != NO_SYSTEM_PROMPT:
        if is_system_prompt_preset_name(inline):
            preset_name = inline
        else:
            return inline

    if preset_name in ("", NO_SYSTEM_PROMPT):
        return None
    return system_prompt_text_for(preset_name)


register_folders()
