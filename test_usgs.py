"""Compatibility entrypoint. Implementation lives in tests.integration.usgs."""
import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("tests.integration.usgs", run_name="__main__", alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module("tests.integration.usgs")
