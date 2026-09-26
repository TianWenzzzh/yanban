"""轮 148：给 `llm_topic` 这条兜底通道补上第一对测试（正向放行 + 反向仍拒）。

为什么补：轮 147 改的就是这条通道吃的闸门，而四条新测试全打在 `_topic_is_shell`/`capture_topic` 上，
`llm_topic` 里 `:181-184` 那三道校验（填充词／壳词／逐字）**一条测试都没走过**——线上 g141 记到的
`mice killing` 正是死在这里，而它在测试眼里是隐形的。
"""
import pathlib

TEST = pathlib.Path("E:/AIC智能体迁移包/code/yanban/tests2/test_phase_a_cognition.py")

NEW = '''

# ---------------------------------------------------------------- 轮 148：模型兜底通道的校验链

def _stub_model(monkeypatch, answer: str) -> None:
    """把 `llm.chat_json` 换成计数桩，并让 mock 关掉——否则 `llm_topic` 第一行就返回空串，
    测的其实是 mock 分支，不是那三道校验。"""
    import llm

    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def fake(prompt: str, **kw):
        return {"topic": answer}

    monkeypatch.setattr(llm, "chat_json", fake)


def test_model_channel_admits_latin_topic(monkeypatch):
    """线上实况当夹具：模型从英语原话里给出纯拉丁 topic，修复前死在壳词闸门（g141→g142）。"""
    _stub_model(monkeypatch, "mice killing")
    assert extractor.llm_topic("I don't want to kill any more mice") == "mice killing"


def test_model_channel_still_rejects_translation_and_boilerplate(monkeypatch):
    """反向：放宽只放宽「拉丁水词 vs 拉丁术语」。模型把英语译成中文（撞逐字校验）、
    以及水词表里的词逐条，仍须返回空串——否则这条通道就成了"什么都能进检索"。"""
    en = "How should I deal with becoming discouraged as a graduate student?"
    _stub_model(monkeypatch, "研究生挫败感处理")
    assert extractor.llm_topic(en) == ""
    assert extractor._BOILER_LATIN, "水词表空了 ⇒ 下面这个循环没有对象"
    for w in sorted(extractor._BOILER_LATIN):
        _stub_model(monkeypatch, w)
        assert extractor.llm_topic(f"tell me more about {w}") == "", f"拉丁水词 {w} 不该从兜底通道漏出去"
'''

raw = TEST.read_bytes()
if "轮 148：模型兜底通道的校验链" in raw.decode("utf-8"):
    print("测试已在，跳过")
    raise SystemExit(0)
nl = "\r\n" if b"\r\n" in raw else "\n"
TEST.write_bytes(raw + NEW.replace("\n", nl).encode("utf-8"))
after = TEST.read_bytes().decode("utf-8")
for name in ("test_model_channel_admits_latin_topic", "test_model_channel_still_rejects_translation_and_boilerplate"):
    if after.count(f"def {name}") != 1:
        raise SystemExit(f"落盘自检不过：{name} 出现 {after.count(f'def {name}')} 次")
print(f"两条测试已追加｜文件行数={after.count(chr(10))}")
