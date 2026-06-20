"""Token Monitor - 监测 Claude API Token 用量"""

import sys
import os

# 自动处理 Windows 控制台编码问题
if sys.platform == "win32":
    # 设置环境变量确保子进程也使用 UTF-8
    if not os.getenv("PYTHONIOENCODING"):
        os.environ["PYTHONIOENCODING"] = "utf-8"
    # 尝试重新配置标准输出编码
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass

__version__ = "0.1.0"
