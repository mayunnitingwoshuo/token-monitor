"""Allow running as: python -m token_monitor"""
import sys
import os

# 确保 Windows 下 UTF-8 输出
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from .cli import cli

if __name__ == "__main__":
    cli()
