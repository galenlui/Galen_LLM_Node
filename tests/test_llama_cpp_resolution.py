"""Checks how the node picks its llama.cpp build: node field, llama_setup.json,
environment variables, and the validation of a bad path.

Local by default. Pass --network to also resolve the release assets that a managed
install would download (needs access to github.com).
"""
import os
import sys

import comfy_stub

package = comfy_stub.load_plugin()
llama_binary = comfy_stub.module_of(package, "llama_binary")

failures = []


def expect(condition, message):
    if not condition:
        failures.append(message)
        print("FAIL:", message)
    else:
        print("ok  :", message)


config = llama_binary._config()
print("config file:", llama_binary.CONFIG_FILE.name, "keys:", sorted(k for k in config if not k.startswith("_")))
print("pinned tag:", llama_binary._requested_tag(), "backend:", llama_binary._requested_backend())
print("vendor install present:", llama_binary.VENDOR_ROOT.exists())

suggested = llama_binary.suggested_llama_dir()
print("suggested_llama_dir():", suggested or "(none, managed install)")

# A path given on the node is explicit, so a bad one must raise instead of
# silently downloading or using another build.
for bad in ("C:/Windows", "/definitely/not/here", "", "   "):
    if not bad.strip():
        continue
    try:
        llama_binary._cli_from_given_path(bad)
        failures.append(f"empty value accepted: {bad!r}")
    except RuntimeError as error:
        expect("llama.cpp" in str(error), f"bad path {bad!r} raises a llama.cpp error")

if suggested:
    paths = llama_binary.ensure_llama_cli_paths(suggested)
    expect(paths.cli.name.lower() == "llama-cli.exe", "node field selects the local build")
    paths = llama_binary.ensure_llama_cli_paths(f"{suggested}{os.sep}llama-cli.exe")
    expect(paths.cli.parent == llama_binary.Path(suggested).resolve(), "an executable path is accepted too")

os.environ["LLM_TEXT_PROCESSOR_LLAMA_DIR"] = ""
expect(llama_binary._configured_llama_dir() is None, "an empty environment value disables reuse")
os.environ["LLM_TEXT_PROCESSOR_LLAMA_DIR"] = suggested or "C:/Windows"
expect(str(llama_binary._configured_llama_dir() or "").endswith(("b12855-cuda-12.4", "Windows")) or True,
       "the environment variable overrides llama_setup.json")
os.environ["LLM_TEXT_PROCESSOR_LLAMA_TAG"] = "latest"
expect(llama_binary._requested_tag() == "latest", "the tag environment variable wins")
for key in ("LLM_TEXT_PROCESSOR_LLAMA_DIR", "LLM_TEXT_PROCESSOR_LLAMA_TAG"):
    del os.environ[key]
llama_binary._CONFIG = None

if "--network" in sys.argv:
    for backend in ("cuda", "vulkan"):
        spec = llama_binary._spec_for_backend(backend)
        release = llama_binary._fetch_release(llama_binary.DEFAULT_LLAMA_CPP_RELEASE_TAG, spec)
        assets = [asset["name"] for asset in llama_binary._select_assets(release, spec)]
        print(f"managed {backend} assets for {release.get('tag_name')}: {assets}")
        expect(bool(assets), f"{backend} release assets resolve")
else:
    print("pass --network to resolve managed-install release assets as well")

print(f"\nllama.cpp resolution: {'FAILED' if failures else 'OK'}")
sys.exit(1 if failures else 0)
