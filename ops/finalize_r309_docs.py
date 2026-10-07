#!/usr/bin/env python3
"""轮 309 收尾：把"证书未闭"的所有措辞改成已闭的事实，并把新读到的两条形状事实写进文档（逐处断言锚点恰好 1 次）。"""
from __future__ import annotations

import pathlib

BASE = pathlib.Path("E:/AIC智能体迁移包")
GUIDE = BASE / "code/team-repo/docs/CALL_GUIDE.md"
HANDOFF = BASE / "code/team-repo/docs/HANDOFF.md"
README = BASE / "code/team-repo/README.md"
STATE = BASE / "code/yanban/docs/RUNTIME_STATE.md"
UNDER = BASE / "code/yanban/docs/UNDERMIND_BORROW.md"
DELIVERY = BASE / "输出/交付/研伴2.0_对外调用指引_v1.md"

EDITS: list[tuple[pathlib.Path, str, str, str]] = []


def add(path: pathlib.Path, old: str, new: str, label: str) -> None:
    EDITS.append((path, old, new, label))


SPAN_EDITS: list[tuple[pathlib.Path, str, str, str, str]] = []


def add_span(path: pathlib.Path, start: str, end: str, new: str, label: str) -> None:
    """把 [start, end) 这一段整块换成 new（end 保留）。两个锚点都必须**恰好出现一次**，
    且 start 必须在 end 之前——不满足就整脚本不落盘（宁可不做，也不做半套）。"""
    SPAN_EDITS.append((path, start, end, new, label))


# ── CALL_GUIDE：三处 ──────────────────────────────────────────────
add(GUIDE,
    "2026-10-07 公网同一句也拿到 `state=awaiting-completion` ＋ 915 字产物；🔴 证书那格还差一次人工登录（见下面\"在册身份\"那段）",
    "2026-10-07 14:2x 起 **SDK 默认档照卡调已通**（`identity_binding_enabled=True`＋`expected_partner_aic=…1DHO`\n"
    "     ⇒ 进到协议层 `-32001`＝服务端应答；同一发裸 HTTP 也拿到 `awaiting-completion`＋915 字产物）",
    "GUIDE 表格 TLS 行")

add(GUIDE,
    """服务端账本的 callee 三处都已现读对齐这颗 …1DHO；🔴 **TLS 终结器上那张证书还是上一版 …1022**，
换证要一次人工 `acps-cli auth login`（登录后一条命令跑完：签发→CN/SAN/EKU 三道校验→换证→失败自动回滚→照新卡复验）。
在那之前，请按上面第一条（裸 HTTP `:8031/rpc`）或关掉 SDK 身份绑定的形状调；用 SDK 默认档＋
`expected_partner_aic=…1DHO` 会停在证书 CN 那一步。）""",
    """服务端账本的 callee 三处都已现读对齐这颗 …1DHO；**TLS 证书也已换成这颗**（`CN=…1DHO`、
`SAN=URI:acps://…1DHO`、EKU=serverAuth、notAfter 2026-11-25、签发方 Agent CA Intermediate）
⇒「在册卡 / 线上运行身份 / 服务器证书身份」三者现在逐字一致。SDK 默认档照卡调实测进到协议层
（三臂复验 `CANCALL_RC=0`：照卡通；把 `expected_partner_aic` 换成上一版 …1022 会被
`SenderIdentityMismatchError` 拦住——这条分辨力负控证明断言真在验，不是摆设。）""",
    "GUIDE 身份段")

add(GUIDE,
    """   （实测 `OLDCARD_RC=0`）。🔴 1.5.0（`…1022`）那张：**等证书迁完就删**（已拍板）；在它还在的这段时间，
   照它来的调用会撞上"卡说 …1DHO、服务器答 …1DHO、证书 CN 还是 …1022"这一格不一致。""",
    """   （实测 `OLDCARD_RC=0`）。1.5.0（`…1022`）那张死路卡**已于 2026-10-07 14:2x 删除**
   （`delete_r309_superseded_record.py` 四道护栏后执行，回执 `status=deleted`、`agent list` 复问已不在名下，
   `DELETE_RC=0`）；discovery 里的移除有 10—40 分钟延迟，由 `wait_r309_oldcard_gone.py` 在盯
   ——在它消失之前，照 1.5.0 那张卡来的调用会撞上域名 SNI 被链路重置（那条 URL 本来就是死路）。""",
    "GUIDE 第四节第 1 条尾巴")

add_span(GUIDE,
    "2. ⏳ **证书这一格还差一次人工登录**",
    "3. ✅ **心跳上报这一格已修到我方能做的边界**",
    """2. ✅ **证书这一格已闭上**（2026-10-07 14:2x，用户重登后一次跑完）：`migrate_r309_identity.py` M0—M7 全过
   ⇒ `MIGRATE_RC=0`。取 EAB → 签 serverAuth 证书 → openssl 三道校验（CN／SAN URI／EKU）→ 换终结器证书
   并用**无 SNI 与 SNI=IP 两条臂**读 peer CN 都要等于 …1DHO → 注入 5 颗文件逐字节对账 → 自调回路重启后重读身份
   → 照 …1DHO 卡做默认档 SDK 复验 `REACHED_PROTOCOL`（三臂独立复验 `CANCALL_RC=0`，含一条分辨力负控：
   把 expected 换成上一版 …1022 必须被 `SenderIdentityMismatchError` 拦住）。
   回滚点：`/root/yanban_tls_r308/certs/server.{pem,key}.bak_r309`（M4 不过时脚本自己写回并 restart）。
   证书形状不变：`SAN=URI:acps://<AIC>`、无 DNS/IP ⇒ 客户端仍须「Agent CA ＋ `CERT_REQUIRED` ＋
   只关 check_hostname（主机名这一维，链校验保留）」；SDK 默认档现在可以直接用，不必再关身份绑定。

""",
    "GUIDE 第四节第 2 条（整段替换）")

# ── README：一处 ─────────────────────────────────────────────────
add(README,
    """  - 🔴 **唯一未闭的一格**：TLS 终结器上还挂着上一版 `…1022` 的证书；换证需一次人工 `acps-cli auth login`，
    登录后跑 `ops/migrate_r309_identity.py`（签发→三道校验→换证→照新卡复验，失败自动回滚）。""",
    """  - ✅ 2026-10-07 14:2x 证书这一格已闭：`ops/migrate_r309_identity.py` M0—M7 全过（`MIGRATE_RC=0`），
    现在**在册卡 / 运行身份 / 证书身份三者逐字一致**（三臂复验：照 …1DHO 卡 SDK 默认档 `REACHED_PROTOCOL`，
    把 expected 换成旧那颗必须 BLOCKED＝分辨力负控）；1.5.0 那张死路卡已按拍板删除（`DELETE_RC=0`）。""",
    "README 进度行")

# ── HANDOFF：把"下一步（等一次登录）"换成执行记录 ────────────────
add(HANDOFF,
    """- **下一步（等一次登录）**：跑 `ops/migrate_r309_identity.py` 闭掉证书那一格 → 照 …1DHO 卡复验 `REACHED_PROTOCOL` →
  按拍板删除 1.5.0 记录（去掉死卡）→ 用 `acps-cli monitor heartbeat liveness <AIC>` 或控制台读平台侧心跳是否 alive。""",
    """- **14:2x—14:4x 追加：证书那一格已闭（用户重登后一次跑完）**。`ops/migrate_r309_identity.py` M0—M7 ⇒
  `MIGRATE_RC=0`：EAB 取到 → 签 `r309_1DHO_server.pem` → openssl 三道（CN=…1DHO／SAN=URI:acps://…1DHO／EKU serverAuth，
  notAfter 2026-11-25、签发方 Agent CA Intermediate）→ 换终结器证书后用**无 SNI 与 SNI=IP 两条臂**读 peer CN 都==…1DHO
  → 注入 5 颗 `INJECT_RC=0` → `/health`、运行时卡、账本 callee 三处现读一致 → 回路重启重读身份 →
  照 …1DHO 卡默认档 SDK 复验 `REACHED_PROTOCOL`。三臂独立复验在 `输出/证据/轮309/平台照卡能否调通_迁移后三臂.log`
  （`CANCALL_RC=0`）：A1 照卡通、A2 把 expected 换成旧那颗 …1022 **必须 BLOCKED**（这条是分辨力负控——它要也通，
  说明身份断言根本没在验，A1 的"通"就不算证据）、A3 明文那条一发真检索照旧 `awaiting-completion`。
  随后按拍板删 1.5.0（`delete_r309_superseded_record.py` 四道护栏：登录态活着→原卡先存证→现役 1.5.1 必须在→
  公开 8443 的 peer CN 已是新那颗 ⇒ 才动手；回执 `status=deleted`、`agent list` 复问已不在名下 ⇒ `DELETE_RC=0`），
  discovery 移除由 `wait_r309_oldcard_gone.py` 在盯（轮 308c 实测该移除有 10—40 分钟延迟，"删完立刻还在"不等于失败）。
  心跳那一格另加一条**闭环**证据（比按窗口抽样强）：`probe_r309_heartbeat_roundtrip.py` 从共享卷取**现役那颗的一条真实心跳**
  原样送进 `amp.heartbeat`，再用 Produce 回执的 base_offset 从主题里 Fetch 回来**逐字比对相等**，批次 ts_type=1
  （`RT_RC=0`）。业务验收在迁移后复跑仍 `AC_RC=0`。
- **仍未闭的两格（外部依赖，写清楚不粉饰）**：①平台 monitor 的 `heartbeat liveness` 读数——`wt.ioa.pub` 上
  该路径没有对外 JSON 端点（`/heartbeat/...`、`/api/heartbeat/...`、`/acps-amp-v1/...` 全部回落到控制台 HTML），
  CLI 又指向 `localhost:9009` ⇒ 只能从平台控制台的页面读（要人配合点一次）；我方侧能证的已到边界（送得进去、
  时间戳由平台打、DLQ 未涨）。②平台后台"被调用次数"的**绝对值**仍远低于我方账本——已量清是双侧配对口径
  （对方 caller 不上报就配不上）＋每换一版计数分裂到新一颗，不是新故障。""",
    "HANDOFF 追加执行记录")

# ── RUNTIME_STATE 的 G1 权威行：去掉"进行中"，补上部署与验收 ──────
add(STATE,
    "G1 pytest=862 passed / 5 deselected ✅（2026-10-07 轮 309 进行中：",
    "G1 pytest=862 passed / 5 deselected ✅（2026-10-07 14:4x，轮 309（**已部署**：碰了产品代码 ⇒ `inject_r306_partner_files.py` 5 颗线上 sha 与本地逐字相等 `INJECT_RC=0`，随后身份/证书迁移 `migrate_r309_identity.py` M0—M7 `MIGRATE_RC=0`；业务验收从公网复跑 `AC_RC=0`、DOI 逐颗回库可核验 `AC_RC=0`、心跳闭环 `RT_RC=0`、卡片可达哨兵补了 mTLS 那条臂；",
    "RUNTIME_STATE G1 行")

# ── 未决 77：① 与 ⑤ 各换一处措辞 ────────────────────────────────
add(UNDER,
    """**只剩证书那半截**：`migrate_r309_identity.py` M0—M7 备好（EAB→签发→三道校验→换终结器两条臂（无 SNI／SNI=IP）→注入 6 颗→回路重读→照 …1DHO 卡复验），但 `acps-cli agent list` 现读 `Invalid refresh token (status=401)` ⇒ 要人工 `login_wutong.bat`，登录后**立刻**跑（token 服务端约 1 小时就不认）。""",
    """证书那半截 **2026-10-07 14:2x 已闭**：用户重登后 `migrate_r309_identity.py` M0—M7 一次跑完 ⇒ `MIGRATE_RC=0`
    （EAB→签发→openssl 三道 CN/SAN/EKU→换终结器后用**无 SNI 与 SNI=IP 两条臂**读 peer CN 都==…1DHO→注入 5 颗→
    回路重读→照 …1DHO 卡默认档 SDK 复验 `REACHED_PROTOCOL`）；三臂独立复验 `CANCALL_RC=0`（含一条分辨力负控：
    把 `expected_partner_aic` 换成旧那颗 …1022 **必须** `SenderIdentityMismatchError`，它若也通就说明断言没在验）。
    回滚点 `/root/yanban_tls_r308/certs/server.{pem,key}.bak_r309`。1.5.0 死卡随后按拍板删除（`DELETE_RC=0`，
    回执 `status=deleted`；discovery 移除由 `wait_r309_oldcard_gone.py` 在盯，轮 308c 实测有 10—40 分钟延迟）。
    🔴 顺手量到两条仪器事实，写给后人：①Produce v3 回执里 error_code 是 **INT16**（`>ih` 之后再 `>q` 取 base_offset），
    首版按 `>iqq` 读会把一次成功的 produce 读成"error 98"；②`acps-cli monitor` 在 `wt.ioa.pub` 上读不到
    liveness JSON（该路径回落成控制台 HTML），所以平台侧心跳"是否 alive"只能从页面读，我方只能证到"送进去且没进 DLQ"。""",
    "未决 77 ①证书段")

add(UNDER,
    "⑤**还差的两格读数**（不粉饰）：平台榜远低于我们自己的账本（现读 callee …1022=26、caller LDR001=83，而自调回路已发 346 发）⇒ 聚合口径/滞后未查明，需要一次现量归因；",
    "⑤**还差的两格读数**（已量清，不再挂「未查明」）：平台榜数值远低于我方账本（24h 窗口现读 callee …1022=26、caller LDR001=83，而账本同一时段 callee 395＋caller 443 行）——成因是**配对口径**（只有一侧记录到平台就不算一次）＋**逐小时窗口常全零、要按 24h 取数**＋**每换一版计数从新那颗起算**，不是聚合坏了；我方侧能做的（双侧都上报、correlation 逐字相同、迁移后重启回路让它重读身份）都已做完；",
    "未决 77 ⑤计数段")


def main() -> int:
    per_file: dict[pathlib.Path, str] = {}
    problems = []
    for path, old, new, label in EDITS:
        t = per_file.get(path, path.read_text(encoding="utf-8"))
        n = t.count(old)
        if n != 1:
            problems.append("%s：锚点命中 %d 次（期望 1）" % (label, n))
            continue
        per_file[path] = t.replace(old, new, 1)
        print("OK|" + label, flush=True)
    for path, start, end, new, label in SPAN_EDITS:
        t = per_file.get(path, path.read_text(encoding="utf-8"))
        if t.count(start) != 1 or t.count(end) != 1:
            problems.append("%s：区间锚点不唯一（start %d 次、end %d 次）"
                            % (label, t.count(start), t.count(end)))
            continue
        i, j = t.index(start), t.index(end)
        if i >= j:
            problems.append("%s：start 在 end 之后 ⇒ 判线不成立" % label)
            continue
        per_file[path] = t[:i] + new + t[j:]
        print("OK|%s（替换 %d 字→%d 字）" % (label, j - i, len(new)), flush=True)
    if problems:
        for p in problems:
            print("PROBLEM|%s" % p, flush=True)
        print("DOCS_RC=3（一处都没写，避免半套）", flush=True)
        return 3
    for path, text in per_file.items():
        path.write_text(text, encoding="utf-8")
    DELIVERY.write_bytes(GUIDE.read_bytes())
    print("SYNC|交付件==CALL_GUIDE：%s" % (DELIVERY.read_bytes() == GUIDE.read_bytes()), flush=True)
    print("DOCS_RC=0", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
