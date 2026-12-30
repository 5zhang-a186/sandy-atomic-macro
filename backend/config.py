# -*- coding: utf-8 -*-
"""
运行时配置

所有配置都通过环境变量覆盖，便于本地直接运行、容器部署和前端联调。
真实密钥只写在 backend/.env（已被 .gitignore 排除），仓库里只保留 .env.example。

设计约束：
1. 本模块不在代码中内置任何密钥默认值。密钥缺失时由 llm.py 在真正发起请求时
   抛出明确错误，而不是静默使用一个可能已泄露的默认值。
2. 规划（planner）与通用对话（llm）分成两组配置：规划需要更低温度、更大输出，
   且允许单独指向更强或更便宜的模型，避免两类任务互相牵制。
"""
from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
import os

BACKEND_DIR = Path(__file__).resolve().parent

# 必须在读取任何环境变量之前加载 .env，否则读到的仍是系统环境里的旧值
load_dotenv(BACKEND_DIR / ".env")

# ---------------------------------------------------------------------
# 对话 / 规划模型（OpenAI 兼容协议，可指向官方、火山方舟、DeepSeek、Ollama 等）
# ---------------------------------------------------------------------
# 默认留空而不是写死地址：由使用者显式配置，避免误连到他人账号。
LLM_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip()
LLM_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()

# 规划专用覆盖项。留空表示复用上面的通用配置，
# 用于「对话用便宜模型、规划用强模型」这类成本/效果权衡。
PLANNER_MODEL = os.getenv("PLANNER_MODEL", "").strip()
PLANNER_BASE_URL = os.getenv("PLANNER_BASE_URL", "").strip()
PLANNER_API_KEY = os.getenv("PLANNER_API_KEY", "").strip()

# ---------------------------------------------------------------------
# 生成参数
# ---------------------------------------------------------------------
# 温度：规划任务取 0.0 保证可复现；文字问答取 0.2 兼顾稳定与自然。
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
# 单次输出上限，防止模型无限输出拖垮 SSE 连接和计费。
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))
