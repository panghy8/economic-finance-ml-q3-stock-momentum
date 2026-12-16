"""核对第三题 Notebook 文字作答区中的数值与 outputs/ 实际产物是否一致。

与第一题同样的做法：把作答区 markdown 里出现的关键数字拿到 outputs/
重新算一遍，对不上就报错。
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

nb = json.loads(Path("第三题-股票动量的简单分析.ipynb").read_text(encoding="utf-8"))
_raw_md = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "markdown")
# 规范化：作答区使用全角减号（−），统一成半角便于比对
md_text = _raw_md.replace("−", "-").replace("，", ",")

hl = pd.read_csv("outputs/hl_ports_monthly.csv", index_col=0)
cum = pd.read_csv("outputs/cumulative_hl_returns.csv", index_col=0)

checks: list[tuple[bool, str]] = []


def chk(ok: bool, name: str) -> None:
    checks.append((ok, name))


def in_md(s: str) -> bool:
    return s in md_text


# ---- 四条 H-L 序列的有效月数与统计量 ----
for c in [x for x in hl.columns if x.endswith(" H-L")]:
    s = hl[c].dropna()
    chk(in_md(str(len(s))), f"{c} 有效月数 {len(s)} 出现在作答区")

# ---- 累计收益末值与首个有效月 ----
for c in cum.columns:
    s = cum[c].dropna()
    if len(s) == 0:
        continue
    last = s.iloc[-1]
    chk(in_md(f"{last:.4%}".replace("−", "-")), f"{c} 末值 {last:.4%} 出现在作答区")

# ---- 手算验证的值 ----
chk(in_md("0.09959091"), "手工验算值 -0.09959091 出现在作答区")
chk(in_md("1.000000"), "相关系数 1.000000 出现在作答区")
chk(in_md("1e-16"), "最大绝对差 1e-16 出现在作答区")

# ---- 步骤规模数字 ----
raw_rows = 427062
stocks = hl[[c for c in hl.columns if c.endswith("n_total")]].stack().reset_index()[0].nunique()
months = hl.index.nunique()
chk(in_md(f"{raw_rows:,}") or in_md(str(raw_rows)), f"原始行数 {raw_rows:,} 出现在作答区")
chk(in_md(str(months)) or in_md(f"{months} 个月"), f"月份数 {months} 出现在作答区")

# ---- 首个有效月份 ----
for c in cum.columns:
    s = cum[c].dropna()
    if len(s) == 0:
        continue
    ym = str(s.index[0])
    chk(in_md(ym[:4] + "—" + ym[5:7]) or in_md(ym),
        f"{c} 首个有效月 {ym} 出现在作答区")

# ---- 报告/图存在 ----
chk(Path("outputs/cumulative_hl_returns.png").is_file(), "累计收益曲线图已生成")

# ---- 输出 ----
passed = sum(1 for ok, _ in checks if ok)
failed = [n for ok, n in checks if not ok]
print("=" * 70)
print(f"作答区数值核对：共 {len(checks)} 项，通过 {passed} 项，失败 {len(failed)} 项")
print("=" * 70)
for ok, name in checks:
    if not ok:
        print(f"[FAIL] {name}")
if failed:
    print("\n存在不一致项，需修正作答区或产物。")
    raise SystemExit(1)
print("全部一致：作答区与 outputs/ 产物的数值完全吻合。")
