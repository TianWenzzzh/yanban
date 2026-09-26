"""稳健下载官方附件（处理 TLS 提前关闭 / 断流重试），并校验 PDF 完整性。"""

from __future__ import annotations

import ssl
import sys
import time
import urllib.request
from pathlib import Path

DST = Path(r"E:\AIC智能体迁移包\输出\官方附件")
DST.mkdir(parents=True, exist_ok=True)

BASE = "https://www.aicomp.cn/wp-content/uploads/2026/08/"
FILES = {
    "附件1_竞赛规则及作品提交要求.pdf": "附件1AIC·智能体互联竞赛规则及作品提交要求.pdf",
    "附件2_技术报告参考大纲.pdf": "附件2AIC·智能体互联技术报告参考大纲.pdf",
}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch(name: str, remote: str, attempts: int = 5) -> bool:
    url = BASE + urllib.parse.quote(remote)
    target = DST / name
    for i in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=90, context=CTX) as r:
                declared = r.headers.get("Content-Length")
                data = b""
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    data += chunk
            ok = data.startswith(b"%PDF") and data.rstrip().endswith(b"%%EOF")
            print(f"  [{i}] 收到 {len(data)}B  声明 {declared}  头={data[:5]!r}  尾={data[-8:]!r}  完整={ok}")
            if ok and (declared is None or len(data) == int(declared)):
                target.write_bytes(data)
                print(f"  ✅ 保存 {target.name} ({len(data)}B)")
                return True
            if data:
                target.write_bytes(data)
        except Exception as e:  # noqa: BLE001
            print(f"  [{i}] {type(e).__name__}: {e}")
        time.sleep(2)
    print(f"  ❌ {name} 重试 {attempts} 次仍未完整")
    return False


def main() -> int:
    import urllib.parse  # noqa: F401  (确保 quote 可用)
    print(f"下载目录：{DST}")
    ok = 0
    for name, remote in FILES.items():
        print(f"\n→ {name}")
        if fetch(name, remote):
            ok += 1
    print(f"\n完成 {ok}/{len(FILES)}")
    return 0 if ok == len(FILES) else 1


if __name__ == "__main__":
    import urllib.parse
    sys.exit(main())
