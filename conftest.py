import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

# 测试默认走 mock，保证离线/确定性；显式设置可覆盖（.env 不会反向覆盖已存在的 env）
os.environ.setdefault("LLM_PROVIDER", "mock")
os.environ.setdefault("VLM_PROVIDER", "mock")
os.environ.setdefault("DASHSCOPE_API_KEY", "")
