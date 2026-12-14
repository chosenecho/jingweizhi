"""Compatibility entrypoint. Implementation lives in src.jingweizhi.sources.expand_strength."""
import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("src.jingweizhi.sources.expand_strength", run_name="__main__", alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module("src.jingweizhi.sources.expand_strength")
