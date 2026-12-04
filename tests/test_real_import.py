"""Imports the plugin through the real ComfyUI modules of this installation and
checks that both nodes register with the expected interface. Needs ComfyUI and
therefore torch; run it with the ComfyUI python interpreter.
"""
import sys
from pathlib import Path

import comfy_stub

if not (comfy_stub.COMFY_ROOT / "main.py").is_file():
    print(f"skip: no ComfyUI checkout at {comfy_stub.COMFY_ROOT}")
    sys.exit(0)

sys.path.insert(0, str(comfy_stub.COMFY_ROOT))

import folder_paths  # noqa: F401,E402
import comfy.model_management  # noqa: F401,E402

import importlib.util

spec = importlib.util.spec_from_file_location(
    comfy_stub.PACKAGE_NAME,
    comfy_stub.PLUGIN_ROOT / "__init__.py",
    submodule_search_locations=[str(comfy_stub.PLUGIN_ROOT)],
)
package = importlib.util.module_from_spec(spec)
sys.modules[comfy_stub.PACKAGE_NAME] = package
spec.loader.exec_module(package)

print("class mappings:", sorted(package.NODE_CLASS_MAPPINGS))
print("display names:", sorted(package.NODE_DISPLAY_NAME_MAPPINGS.values()))

failures = []
for class_name in ("LLMTextProcessor_MOD", "LLMTextProcessor_CN"):
    if class_name not in package.NODE_CLASS_MAPPINGS:
        failures.append(f"{class_name} is not registered")
        continue
    node_class = package.NODE_CLASS_MAPPINGS[class_name]
    defs = node_class.INPUT_TYPES()
    labels = []
    for group in ("required", "optional"):
        for name, info in defs[group].items():
            display = info[1].get("display_name", name) if len(info) > 1 else name
            labels.append(f"{name}->{display}")
    print(f"\n{class_name}: title={getattr(node_class, 'TITLE', '')}")
    print("  outputs:", node_class.RETURN_NAMES)
    print("  inputs:", ", ".join(labels))

llama_binary = sys.modules[f"{comfy_stub.PACKAGE_NAME}.llama_binary"]
print("\nresolved llama.cpp:", llama_binary.ensure_llama_cli_paths().cli)

for failure in failures:
    print("FAIL:", failure)
print(f"\nreal ComfyUI import: {'FAILED' if failures else 'OK'}")
sys.exit(1 if failures else 0)
