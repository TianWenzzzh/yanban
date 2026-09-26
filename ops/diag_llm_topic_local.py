"""一次性诊断：`llm_topic` 在本机到底是「被跳过」还是「真的发请求然后失败」？

这决定 g139 那个 0/206 读数是不是我想要的东西：
- 若 LLM_MOCK 未设而请求真的发出去又抛异常 ⇒ `topic` 恒空 ⇒ 我量到的是「规则通道单独放行几条」，
  而文件头写的「零模型调用、零网络」是假的（还白烧了 206 次请求尝试）。
- 只发 1 次请求，不复跑全池；不打印任何密钥，只打印「有没有配 key」的布尔值与耗时。
"""
from __future__ import annotations

import os
import pathlib
import sys
import time

ROOT = pathlib.Path("E:/AIC智能体迁移包/code/yanban")
sys.path[:0] = [str(ROOT)]

import llm  # noqa: E402
from companion.intent import extractor  # noqa: E402

print(f"env LLM_MOCK={os.environ.get('LLM_MOCK')!r}｜llm.LLM_MOCK={llm.LLM_MOCK!r}"
      f"｜extractor 侧看到={extractor.llm_topic.__module__}")
print(f"llm 里是否有 key 形状的对象：API_KEY 非空={bool(getattr(llm, 'API_KEY', ''))}"
      f"｜BASE_URL 非空={bool(getattr(llm, 'BASE_URL', ''))}")

t0 = time.monotonic()
out = extractor.llm_topic("How do I find related works for my graph neural network survey?")
dt = time.monotonic() - t0
print(f"单次 llm_topic 耗时={dt:.2f}s｜返回={out!r}")
print(f"结论：耗时 >1s ⇒ 真发了网络请求（未设 LLM_MOCK）；<0.2s ⇒ 走异常快速返回或被跳过")
