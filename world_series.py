"""Compatibility entrypoint. Implementation lives in src.jingweizhi.world.world_series."""
import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("src.jingweizhi.world.world_series", run_name="__main__", alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module("src.jingweizhi.world.world_series")
