"""把事项二那场的容器边车原样收回成证据文件（provenance 头 + 逐字正文，不抄第二份数字）。"""
import pathlib
import sys

OUT = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/evidence/g163_gap_subquery_ab_v2.txt")
SIDE = "/tmp/probe_out_probe_gap_subquery_ab_v2.txt"

FETCHED = pathlib.Path(r"C:/Users/Public/g163_body.txt")   # fetch_probe_output.py 取回的权威边车
if not FETCHED.is_file():
    print(f"判读：{FETCHED} 不在 ⇒ 先用 fetch_probe_output.py 取回边车，别拿本地半份日志充当读数")
    sys.exit(2)
body = FETCHED.read_text(encoding="utf-8", errors="replace")
if "判读：" not in body:
    print("判读：取回的边车里没有收尾判定行 ⇒ 这份读数不完整，不落证据（RC=2）")
    sys.exit(2)
head = (
    "事项二：P3 缺口→子查询 A/B 第二场（新预登记，轮 155，2026-09-26 05:3x 起跑）\n"
    "母体 = 15 对「首问即放行」真人料（g162_ab_cases_first.json，由 select_ab_cases.py --only first 选）。\n"
    "为什么换母体：g161 的交叉表——第一场 24 对里 chip 框 15 对可用 0、首问框 9 对可用 9（处理前维度）。\n"
    "判据跑前写死在仪器文件头（S1—S8），其中两处是本场新加的：\n"
    "  · S3 统计口径改成合并池率 + 配对 bootstrap 95% CI（上一场把逐对比率乘 1000 相加当「合计」）；\n"
    "  · S8 可用对少于尝试对数 ⇒ 拒绝充当预登记结果（RC=4）。\n"
    "起跑命令：MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/run_cloud_probe.py\n"
    "  E:/AIC智能体迁移包/输出/scripts/probe_gap_subquery_ab_v2.py\n"
    "  E:/AIC智能体迁移包/code/yanban/docs/evidence/g162_ab_cases_first.json\n"
    "  --cases /tmp/g162_ab_cases_first.json --detach\n"
    "权威副本 = 容器边车 " + SIDE + "（取回工具判「末 3 行含收尾行 ⇒ 读数完整」）\n"
    "仪器已冻进 tools/snapshots/measure-20260926g（sha 见该目录 README，测试钉住）。\n"
    + "=" * 70 + "\n"
)
OUT.write_bytes((head + body).replace("\n", "\r\n").encode("utf-8"))
txt = OUT.read_bytes().decode("utf-8")
need = ["S1 操纵自证", "S2 可用对", "S4 延迟", "合计 ", "判读："]
# S3/样本量只有**过了 S2 门槛**才会打印：未测场没有这两段是正确行为，硬要求它反而会把
# 一份正常的「未测」读数判成"取回不全"。所以按结果分档要求。
if "未测" not in txt:
    need += ["S3 分开报", "样本量定性"]
else:
    need += ["逐条归因"]
miss = [k for k in need if k not in txt]
print(f"落地 {OUT.stat().st_size} 字节｜缺段落={miss or '无'}")
sys.exit(0 if not miss else 2)
