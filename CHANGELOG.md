# Changelog

## 1.0.0

First release under the name Galen_LLM_Node, rebuilt from
ComfyUI-LLM-text-processor-MOD.

### Added

- Chinese node `本地LLM·提示词处理器（中文）`: one connectable 系统提示词 text
  input, a `llama.cpp 路径` field, and 输出净化 (严格 / 标准 / 关闭) so the first
  output is prompt text only. Reasoning and llama.cpp speed are separate outputs.
- `llama_setup.json` plus `LLM_TEXT_PROCESSOR_LLAMA_DIR` to reuse a llama.cpp build
  that is already on the machine, which keeps the plugin folder at a few dozen
  kilobytes.
- `LLM_TEXT_PROCESSOR_LLAMA_TAG` and `LLM_TEXT_PROCESSOR_BACKEND` for the managed
  install, including `latest`.
- `tests/` with an offline suite and a local-engine run, plus a CI workflow.
- GitHub Pages landing page under `docs/` and a Comfy Registry publish workflow
  (`.github/workflows/publish.yml`, skipped until `REGISTRY_ACCESS_TOKEN` is set),
  with `.comfyignore` keeping tests, docs and CI out of the published package.

### Changed

- Pinned llama.cpp release for managed installs: b8840 -> b12948 (CUDA 13.5).
- Downloads are checked against their published size, retried, and each archive is
  tracked separately, so an interrupted install only re-fetches what is missing.
- Release tools the node never launches are removed after extraction, and older
  `vendor/llama.cpp/*` folders plus interrupted download folders are deleted.
- Vulkan is available as a managed backend, with `auto` choosing CUDA when
  `nvidia-smi` is present.
- `system_prompt` on the English node became a text box that accepts a String
  link; its preset picker is now `system_prompt_preset`, appended last so saved
  graphs keep restoring correctly.

### Fixed

- A truncated archive (HTTP closing early) no longer extracts into a half
  installed, silently broken vendor folder.
- Graphs saved before `system_prompt_preset` existed no longer shift every later
  widget value by one position.

## Earlier history

See the upstream repositories listed in `NOTICE`.
