"""Compatibility entrypoint. Implementation lives in src.jingweizhi.geography.geonames_local."""
import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("src.jingweizhi.geography.geonames_local", run_name="__main__", alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module("src.jingweizhi.geography.geonames_local")
