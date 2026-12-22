"""Sandbox entrypoint: copy PREDICTED.json to /output. Live trading is bot.py."""
import os, shutil
from pathlib import Path
def main():
    src=Path(os.environ.get("MAKEFUN_BOT_DIR","/bot"))/"PREDICTED.json"
    dst=Path(os.environ.get("MAKEFUN_OUTPUT_DIR","/output"))
    dst.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst/"PREDICTED.json")
    return 0
if __name__=="__main__":
    raise SystemExit(main())
