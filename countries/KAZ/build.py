import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def render(): return (ROOT/"profile.json").read_bytes()
if __name__=="__main__": print("profile snapshot")
