#!/usr/bin/env bash
# ============================================================================
# 轮 316 部署：给在册智能体（…1DHO）补上**槽位主题抽取**
#
# 现象：外部 Leader 发来的任务原文「主题：X」「X主题」「主题是X」「「X」主题」
#       被按词序抓成「相关的论文」「论文」「检索」⇒ 不管问什么，送库的都是同一个
#       泛词，调用方看到的永远是"主题"。
#
# 线上跑的是轮 309 的代码（行为指纹比对确认），这份补丁只在它上面改**一个文件**：
#   yanban/literature_partner.py —— 新增 `_slot_topic`（槽位优先）+ 泛化尾巴判否。
# companion/ 两个文件保持轮 309 原样（改动面最小）。
#
# 用法：整段复制到服务器的 Workbench 终端执行（需要 docker 权限）。
# 回滚：cp /tmp/lp309.bak /opt/yanban/yanban/literature_partner.py \
#   && sudo docker cp /opt/yanban/yanban/literature_partner.py yanban-literature-1:/app/ \
#   && sudo docker restart yanban-literature-1
# ============================================================================
set -euo pipefail
B64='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'
EXPECT_MD5='3750fbb46f03a5009ed099a021c6e10e'
cd /opt/yanban

echo "[1/5] 备份当前文件到 /tmp/lp309.bak"
cp yanban/literature_partner.py /tmp/lp309.bak

echo "[2/5] 解开补丁并应用"
echo "$B64" | base64 -d | gunzip > /tmp/r316.patch
git apply --unsafe-paths /tmp/r316.patch || patch -p1 -d /opt/yanban < /tmp/r316.patch

echo "[3/5] 校验 md5（不符就中止，不动线上）"
GOT=$(md5sum yanban/literature_partner.py | awk '{print $1}')
if [ "$GOT" != "$EXPECT_MD5" ]; then
  echo "PATCH_MISMATCH got=$GOT want=$EXPECT_MD5"
  echo "线上文件与轮 309 不同，补丁没生效；原文件已备份在 /tmp/lp309.bak"
  exit 1
fi
echo "      PATCH_OK md5=$GOT"

echo "[4/5] 送进容器并重启"
sudo -n docker cp yanban/literature_partner.py yanban-literature-1:/app/literature_partner.py
sudo -n docker restart yanban-literature-1

echo "[5/5] 等待起来并自检"
for i in $(seq 1 20); do
  if curl -s -m 5 http://127.0.0.1:8031/health >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -s -m 15 http://127.0.0.1:8031/health; echo

echo
echo "=== 部署完成 ==="
echo "从公网打一发 mTLS 验收（在仓库 yanban/ 目录下）："
echo "  PYTHONPATH=../ACPs-community/acps-sdk python probe_r315_e2e.py https://47.95.252.83:8443/rpc"
echo "再验主题抽取（应当取到真主题，而不是「相关」「论文」）："
echo "  见 ops/probe_r316_topic.py"
