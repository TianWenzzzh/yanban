"""轮 62：把"主张 → 库里支持/相反计数"显示到引用抽屉里（P2 的最小版）。"""
import pathlib
import py_compile
import sys

F = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\webui\src\pages\Companion.tsx")
s = F.read_text(encoding="utf-8")

REPL = [
    ("""  const [citeEvidence, setCiteEvidence] = useState<
    { i: number; claim: string; spans: { text: string; source: string }[]; note: string } | null>(null);""",
     """  const [citeEvidence, setCiteEvidence] = useState<
    { i: number; claim: string; spans: { text: string; source: string }[]; note: string;
      survey?: { checked: number; support: number; against: number } } | null>(null);"""),
    ("""      .then((d: { spans?: { text: string; source: string }[]; note?: string }) =>
        setCiteEvidence({ i: n, claim, spans: d.spans || [], note: d.note || "" }))""",
     """      .then((d: { spans?: { text: string; source: string }[]; note?: string;
                  survey?: { checked: number; support: number; against: number } }) =>
        setCiteEvidence({ i: n, claim, spans: d.spans || [], note: d.note || "", survey: d.survey }))"""),
    ("""                        : <div className="mt-1 text-gray-500">{citeEvidence.note}</div>}
                    </div>""",
     """                        : <div className="mt-1 text-gray-500">{citeEvidence.note}</div>}
                      {citeEvidence.survey && citeEvidence.survey.checked > 0 && (
                        <div className="mt-1 text-[11px] text-gray-500">
                          库里 {citeEvidence.survey.checked} 篇里有 {citeEvidence.survey.support} 篇写到同一处
                          {citeEvidence.survey.against > 0
                            ? `，其中 ${citeEvidence.survey.against} 篇在同一处写了相反或局限的说法`
                            : ""}（关键词启发式，用来提示该核对哪几篇，不等于结论判定）
                        </div>
                      )}
                    </div>"""),
]
for old, new in REPL:
    if s.count(old) != 1:
        print(f"锚点命中 {s.count(old)} 次：{old[:40]}", file=sys.stderr)
        sys.exit(1)
    s = s.replace(old, new, 1)
F.write_text(s, encoding="utf-8")
print("3 处锚点全部命中")
