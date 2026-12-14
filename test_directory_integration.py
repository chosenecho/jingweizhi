"""Compatibility entrypoint. Implementation lives in tests.browser.directory_integration."""
import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("tests.browser.directory_integration", run_name="__main__", alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module("tests.browser.directory_integration")
