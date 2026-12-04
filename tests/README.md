# Tests

`comfy_stub.py` fakes the two ComfyUI modules the plugin imports
(`folder_paths`, `comfy.model_management`) and derives every path from its own
location, so the tests run from any ComfyUI install without configuration.

| Script | Needs | What it checks |
| --- | --- | --- |
| `test_output_cleaning.py` | nothing | 输出净化 rules of the Chinese node: fences, wrapping quotes, thinking markup, opening and closing wrapper sentences, blank-line collapse |
| `test_widget_order.py` | nothing | New inputs are appended, never inserted: ComfyUI restores `widgets_values` by position, so inserting in the middle shifted every later field in old graphs. Also checks the Chinese node has no preset picker and the Chinese output names |
| `test_llama_cpp_resolution.py` | nothing (add `--network` for release assets) | How the node picks llama.cpp: node field, `llama_setup.json`, environment overrides, validation of a bad path |
| `test_real_import.py` | this ComfyUI + its python | Imports the plugin through the real ComfyUI modules and prints both node definitions with their Chinese labels |
| `test_local_engine.py` | a llama.cpp build and a GGUF under `models/LLM` | Real runs: Chinese node text output purity, English node, passthrough, bad path error, and the image + mmproj path when a pair exists |

Run the offline ones with any python:

```bash
python tests/test_output_cleaning.py
python tests/test_widget_order.py
python tests/test_llama_cpp_resolution.py
```

Run the ComfyUI-dependent ones with the interpreter of that installation, for
example:

```bash
/path/to/ComfyUI/python.exe tests/test_real_import.py
/path/to/ComfyUI/python.exe tests/test_local_engine.py
```

`test_local_engine.py` prints a `skip:` line and exits 0 when no engine or no
model is available, so it is safe to call on a machine without weights.
