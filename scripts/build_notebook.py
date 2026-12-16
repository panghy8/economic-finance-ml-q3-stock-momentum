"""从原题模板构建第三题作答 Notebook。

与第一题同样的做法：读取课程原题模板，替换占位单元格为真实作答代码，
保留全部题干 markdown，不删改题目。
"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf

TEMPLATE = Path("../../第三题/第三题-股票动量的简单分析.ipynb")
TARGET = Path("第三题-股票动量的简单分析.ipynb")

CELLS: list[str] = []


def add(code: str) -> None:
    CELLS.append(code.strip("\n"))


# ===== 第 2 小题（1）：读取 + 连续性检查 =====
add(
    '''
# ---------- 读取与类型转换（本步只读取转换，不填补不删除） ----------
stock_ret_val = read_stock_ret_val()
print("shape:", stock_ret_val.shape)
print("\\ndtypes:")
print(stock_ret_val.dtypes)
print("\\n证券代码样例:", stock_ret_val["证券代码"].head(5).tolist())
print("证券代码长度分布:")
print(stock_ret_val["证券代码"].str.len().value_counts())
print("\\n各列缺失数:")
print(stock_ret_val.isna().sum())

# ---------- （1）检查每只股票的交易月份是否连续 ----------
disc = check_month_continuity(stock_ret_val)
print(f"\\n不连续记录数 = {len(disc)}")
print(f"涉及股票数 = {disc['证券代码'].nunique()}")
print("\\n前 10 条不连续记录：")
display(disc.head(10))
print("\\n间隔分布（与上月相差月数）：")
print(disc["与上月间隔(月)"].value_counts().sort_index().head(10))

# 说明：每只股票的首条记录没有上月观测，不计入不连续记录
first_rows = stock_ret_val.sort_values(["证券代码", "交易月份"]).groupby("证券代码").head(1)
print(f"\\n（对照）每只股票首条记录数 = {len(first_rows)}，这部分按题面规定不计入不连续记录。")
'''
)

# ===== 第 2 小题（2）：补齐网格 + ffill =====
add(
    '''
# ---------- （2）补齐月度网格并前向填充 ----------
stock_ret_val = build_month_grid(stock_ret_val)
print("补齐后 shape:", stock_ret_val.shape)
print("\\ninfo():")
print(stock_ret_val.info())
print("\\n前 10 行：")
display(stock_ret_val.head(10))

# 校验：补齐后每只股票的月份应当连续
chk = check_month_continuity(stock_ret_val)
print(f"\\n补齐后仍不连续的记录数 = {len(chk)}")
'''
)

# ===== 第 2 小题（3）：36 个月筛选 =====
add(
    '''
# ---------- （3）筛选至少拥有 36 个月非缺失回报率观测的股票 ----------
obs = stock_ret_val.groupby("证券代码")["回报率"].apply(lambda s: s.notna().sum())
print(f"筛选前股票数 = {obs.size}")
print("观测数分布（前 10 个最小值）：")
print(obs.sort_values().head(10))
stock_ret_val = filter_min_observations(stock_ret_val, min_obs=36)
print(f"\\n筛选后股票数 = {stock_ret_val['证券代码'].nunique()}")
print(f"筛选后记录数 = {len(stock_ret_val)}")
'''
)

# ===== 第 2 小题（4）：排序 + info + 前 10 行 =====
add(
    '''
# ---------- （4）排序并输出整理结果 ----------
stock_ret_val = stock_ret_val.sort_values(["证券代码", "交易月份"]).reset_index(drop=True)
print("info():")
print(stock_ret_val.info())
print("\\n前 10 行：")
display(stock_ret_val.head(10))
'''
)

# ===== 第 2 小题（5）：四个阶段累积收益 =====
add(
    '''
# ---------- （5）计算四个阶段累积收益 ----------
stock_ret_val = add_stage_returns(stock_ret_val)
print("describe():")
print(stock_ret_val[["R(-3,-1)", "R(-6,-1)", "R(-12,-7)", "R(-36,-25)"]].describe())
print("\\ninfo():")
print(stock_ret_val.info())

# 校验：各指标的非缺失数应等于理论可计算月份数
print("\\n各指标有效记录数：")
for label in ["R(-3,-1)", "R(-6,-1)", "R(-12,-7)", "R(-36,-25)"]:
    n = stock_ret_val[label].notna().sum()
    print(f"  {label:<12} {n}")
'''
)

# ===== 第 3 小题：时间序列分析 =====
add(
    '''
# ---------- 构建多空组合 ----------
hl_ports_df = build_hl_portfolios(stock_ret_val)
hl_only = hl_ports_df[[c for c in hl_ports_df.columns if c.endswith(" H-L")]]
print("info():")
print(hl_only.info())
print("\\ndescribe():")
print(hl_only.describe())
print("\\n前 10 行：")
display(hl_only.head(10))

# 各月分组家数（用于确认分组未退化为空组）
n_cols = [c for c in hl_ports_df.columns if c.endswith("n_total")]
print("\\n每月参与分组的股票数（前 10 行）：")
display(hl_ports_df[n_cols].head(10))

hl_only.to_csv(OUTPUT / "hl_ports_monthly.csv")
print(f"\\n已保存至 {OUTPUT / 'hl_ports_monthly.csv'}")
'''
)

# ===== 第 3 小题：累计收益曲线 =====
add(
    '''
# ---------- 计算并绘制累计收益曲线 ----------
import matplotlib
import matplotlib.pyplot as plt
matplotlib.use("Agg")
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

cum = pd.DataFrame(index=hl_only.index)
for c in hl_only.columns:
    cum[c] = cumulative_from_hl(hl_only[c])
cum.index.name = "交易月份"

print("累计收益（前 12 行）：")
display(cum.head(12))
print("\\n各组合的描述统计：")
print(cum.describe())

print("\\n各组合首个有效月份与最后累计收益：")
for c in cum.columns:
    s = cum[c].dropna()
    if len(s):
        print(f"  {c:<16} 首个有效月 {s.index[0]}  有效月数 {len(s):>3}  "
              f"最后累计 {s.iloc[-1]:>10.4%}")

cum.to_csv(OUTPUT / "cumulative_hl_returns.csv")

# ---------- 绘图 ----------
fig, ax = plt.subplots(figsize=(12, 6))
x = [str(p) for p in cum.index]
for c in cum.columns:
    ax.plot(x, cum[c].values * 100, label=c, linewidth=1.6)
ax.axhline(0, color="gray", ls=":", lw=1)
ax.set_title("四个阶段动量指标的月度高减低(H-L)组合累计收益率")
ax.set_xlabel("交易月份")
ax.set_ylabel("累计收益率（%）")
ax.legend()
ax.grid(alpha=0.3)
plt.xticks(rotation=60, fontsize=8)
plt.tight_layout()
plt.savefig(OUTPUT / "cumulative_hl_returns.png", dpi=150)
plt.show()
print(f"\\n图像已保存至 {OUTPUT / 'cumulative_hl_returns.png'}")
'''
)


def build() -> None:
    nb = nbf.read(TEMPLATE, as_version=4)
    code_cells = [c for c in nb.cells if c.cell_type == "code"]
    placeholders = [c for c in code_cells if not "".join(c.source).strip()]
    print(f"模板代码单元格 {len(code_cells)} 个，其中空占位符 {len(placeholders)} 个")
    print(f"本项目作答代码 {len(CELLS)} 段")
    if len(placeholders) != len(CELLS):
        raise SystemExit(
            f"占位符数量({len(placeholders)})与作答代码数量({len(CELLS)})不一致"
        )
    for cell, code in zip(placeholders, CELLS):
        cell.source = code
        cell.outputs = []
        cell.execution_count = None

    # 插入核心模块导入：放在第一个代码单元格之前，保证导入先于任何调用
    helper = nbf.v4.new_code_cell(
        source=(
            "# 载入本项目的核心计算模块（scripts/core.py）\n"
            "import sys\n"
            "from pathlib import Path\n"
            "sys.path.insert(0, str(Path('scripts').resolve()))\n"
            "import pandas as pd, numpy as np\n"
            "from core import *  # noqa: F401,F403\n"
        )
    )
    first_code_idx = min(i for i, c in enumerate(nb.cells) if c.cell_type == "code")
    nb.cells.insert(first_code_idx, helper)

    nbf.write(nb, TARGET)
    print(f"已生成 {TARGET}")


if __name__ == "__main__":
    build()
