"""从原题模板构建第三题作答 Notebook。

与第一题同样的做法：读取课程原题模板，替换占位单元格为真实作答代码，
保留全部题干 markdown，不删改题目。
"""
from __future__ import annotations

import re
from pathlib import Path

import nbformat as nbf

TEMPLATE = Path("../../第三题/第三题-股票动量的简单分析.ipynb")
TARGET = Path("第三题-股票动量的简单分析.ipynb")

CELLS: list[str] = []


def add(code: str) -> None:
    CELLS.append(code.strip("\n"))


# ---------------------------------------------------------------- 文字作答区
# 题面在第 1 小题留有 "> 请在此说明目录结构、主要规则……" 的文字作答区。
# 键为提示语特征串，值为追加在该 markdown 之后的作答 markdown 全文。
TEXT_ANSWERS: dict[str, str] = {}


def answer(marker: str, text: str) -> None:
    TEXT_ANSWERS[marker] = text.strip("\n")


# ===== 第 1 小题　作答区 =====
answer(
    "请在此说明目录结构、主要规则，以及规则文件、过程记录和迭代经验的存放位置",
    '''
### 一、目录结构

```text
第三题_股票动量分析/
├── CLAUDE.md              项目规则
├── 第三题-股票动量的简单分析.ipynb   作答 Notebook
├── data/                  课程原始数据（只读）
├── scripts/               可重复执行的脚本
│   ├── core.py            核心计算模块
│   └── build_notebook.py  构建本 Notebook
├── outputs/               组合序列、累计收益与曲线图
│   ├── hl_ports_monthly.csv
│   ├── cumulative_hl_returns.csv
│   └── cumulative_hl_returns.png
├── notes/                 任务书与过程材料
│   ├── task-brief.md          任务说明书
│   ├── ai-interaction-log.md  AI 交互记录
│   ├── checks.md              检查清单
│   ├── lessons.md             迭代经验
│   └── 人工复核记录.md          人工核对记录
├── logs/                  运行日志
└── .gitignore             排除 data/ 与缓存
```

**三处位置的具体分工**：

- **规则文件**：`CLAUDE.md`。写在根目录，因为它约束**整条处理链的顺序与口径**，
  放在 `notes/` 会与"过程记录"混淆。
- **过程记录**：`notes/ai-interaction-log.md`。按阶段记录"任务 → AI 执行 → 结果 →
  修改上下文"，是**时间序列**。
- **迭代经验**：`notes/lessons.md`。记录**换一份数据仍然成立的方法**
  （如"窗口方向必须手工验算一次"），与过程记录的区别是不依赖本次具体执行。

### 二、主要规则

规则集中在 `CLAUDE.md`，最关键的是**处理顺序**与**缺失口径**两条主线：

**处理顺序（规则 0）**：
读取与类型转换 → **连续性检查（在补齐之前）** → 网格补齐 → 股票内前向填充 →
36 个月筛选 → 阶段收益 → 多空组合 → 累计收益。

顺序不是随意排的：连续性检查必须在补齐**之前**，否则统计出来的"不连续记录数"
永远是 0，这个指标就失去了意义。

**缺失口径（规则 0.1、6、8、9、11）**：

1. **前向填充后的值视为有效观测值**，参与 36 个月计数、窗口完整性判断与分组计算。
   只有期初无法填充的那些月份才导致窗口缺失。
2. **期初无法填充的缺失保留**，不填 0——0 是真实值，填 0 会伪造"该月零收益"。
3. **阶段收益窗口必须完整**（含两端共 `a-b+1` 个月），有缺失就留空，
   不得截断窗口凑数，也不得把缺失月当 0 参与连乘。
4. **高组或低组为空时 H-L 留空**，不填 0、不用另一组代替。
5. **累计收益的缺失月留空**，不前向填充、不用上月累计值沿用。

另有：证券代码统一 6 位字符串、三个数值列转 float（无法解析的字符转缺失不填 0）、
第（1）步只读取转换不填补不删除、连续性检查中每只股票首条不计入、
网格补齐后按代码与月份升序、每月按 25%/75% 线性插值分位数组内等权、
四条 H-L 序列按月份并集对齐等，共 11 条数据处理规则。

### 三、规则文件、过程记录与迭代经验的存放位置

| 内容 | 位置 | 作用 |
| --- | --- | --- |
| 项目规则 | `CLAUDE.md` | 约束全链条；新增可复用检查可更新，但不得删除原始保护 |
| 任务说明书 | `notes/task-brief.md` | 开工前写清目标/上下文/约束/验证/输出 |
| AI 交互记录 | `notes/ai-interaction-log.md` | 按阶段记录决策、问题与修正 |
| 检查清单 | `notes/checks.md` | 逐项写明判断标准与依据位置 |
| 迭代经验 | `notes/lessons.md` | 沉淀跨任务可复用的方法 |
| 人工复核 | `notes/人工复核记录.md` | 我的核对过程与结论边界 |

### 四、我如何验证 CodeBuddy 对规则的理解

**第一轮：让一个不了解本项目的执行者只读规则文件回答具体问题。**
我让一个独立 AI 代理**只读取 `CLAUDE.md`**，回答六个来自实际处理场景的问题：
某股票 3 月回报率缺失而 2 月、4 月有值时前向填充的结果是什么；
最早月份本身缺失时最终是什么值；`R(-12,-7)` 窗口内有缺失该怎么处理；
只有 30 个月观测的股票能否通过 36 个月筛选；5、6 月有记录、7 月缺失、8 月又有记录
在补齐与连续性统计中分别怎么处理；高组或低组为空时 H-L 与累计收益该是什么。

它答对了主干规则，但**明确指出五处规则未写清楚**：

- **前向填充后的值算不算"非缺失观测值"**、阶段收益判断"窗口内是否有缺失"时
  看原始数据还是填充后数据——文件未明说；
- **连续性检查在补齐之前还是之后**、缺口记在哪条记录上、缺多月怎么计数——未明说；
- **网格补齐时新插入行的字段初值**——未明写；
- **H-L 留空后累计收益曲线在绘图时如何断开**——只规定了空值与不前向填充。

**这一轮的价值在于它暴露了真实漏洞**——我自己读规则时因为已经知道要做什么，
没有察觉这些歧义。我据此补写了规则文件：新增规则 0（明确处理顺序）、
规则 0.1（明确填充值的口径）、规则 2（补"无法解析的字符转缺失，不填 0"）、
规则 4（补"检查在补齐之前、缺口记在后一条记录上、间隔月数如何计算"）、
规则 5（补新插入行初值为缺失）、规则 7（补"填充后"计数）、
规则 8（补"不得把缺失月当 0"）、规则 9（补"不填 0、不用另一组代替"）、
规则 11（补"有效月连乘、缺失月不填充"）。

**第二轮：用机器检查规则是否被真正执行。**
把"补齐后每只股票月份连续""阶段收益有效月份数与理论窗口一致"
"H-L 序列月份为并集""累计收益由 `1+r` 连乘且缺失月留空"
这类要求写进 `notes/checks.md` 的逐项断言，标注判断标准与依据位置。
**规则只有被检查才算落地**。

**第三层验证来自手工验算与跨实现比对。**

- **手工验算**：取证券代码 `000001`，手算 200201—200203 三个月的复利
  $(1-0.140408)(1-0.036087)(1+0.086700)-1 = -0.09959091$，
  与 `R(-3,-1)` 在 200204 的值 **−0.09959091** 完全一致，
  确认了窗口方向是**向前（历史）**的、且窗口含两端共 3 个月。
- **跨实现比对**：本项目成果与另一套独立实现逐月对比，
  **抓到了我自己实现中的一个方向性错误**——最初把窗口存成负数，
  导致 `shift` 取到未来一期数据（前视偏差），H-L 序列因此全为正、
  累计收益达到 2.6 亿 %。这个错误在运行层面完全看不出来：
  Notebook 无报错、表格正常生成、图能画出来。
  修正后与独立实现逐月相关系数 **1.000000**、最大绝对差 **1e-16**，
  四个组合的累计收益末值逐位吻合。

这三次验证对应题面"让 CodeBuddy 读取规则文件，检查其是否准确理解目录结构与项目规则，
确认无误后再开始分析"的要求。**让我确认的关键证据是：规则文件被独立读取后，
执行者能答对、也能指出漏洞；而执行结果经得起手工验算与另一套实现的逐月比对。**

### 五、本题的结果摘要

原始数据 427,062 行、3,686 只股票、216 个月（200201—201912）。

| 步骤 | 结果 |
| --- | --- |
| 证券代码 | 统一为 6 位字符串（原始为整数，长度 1—6 不等） |
| 脏值 | `月个股总市值` 含 `&`、`$`，`回报率` 含 `#`，均转缺失未填 0 |
| 原始回报率缺失 | 2,655 条 |
| 月度不连续记录 | **3,943 条**（每只股票首条不计入） |
| 补齐月度网格后 | 440,830 行，不连续记录 **0** 条 |
| 36 个月筛选后 | **2,938 只股票**、424,107 条记录 |

四条月度高减低（H-L）组合：

| 组合 | 首个有效月 | 有效月数 | 最后累计收益 |
| --- | ---: | ---: | ---: |
| R(-3,-1) H-L | 2002-04 | 213 | 28.4504% |
| R(-6,-1) H-L | 2002-07 | 210 | 132.4721% |
| R(-12,-7) H-L | 2003-01 | 204 | 252.6987% |
| R(-36,-25) H-L | 2005-01 | 180 | -61.6580% |

单月 H-L 的量级不大（均值约 0.002—0.007），累计收益的差异主要来自
**长达 200 个月的复利累积**。四个组合的**起始月份与有效月数都不同**，
因此累计收益末值不能直接横向比较——这一点在第 3 小题与人工复核记录中都会说明。
'''
)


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


def _tables_to_lists(text: str) -> str:
    """把 markdown 表格转成列表形式。

    Jupyter 的 markdown 渲染器不解析引用块内的表格（会原样输出文本），
    因此在引用块内用列表承载同样的信息。
    """
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        stripped = ln.lstrip("> ").strip()
        nxt = lines[i + 1].lstrip("> ").strip() if i + 1 < len(lines) else ""
        if stripped.startswith("|") and re.match(r"^\|?[\s:|-]+\|?$", nxt) and "-" in nxt:
            header = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].lstrip("> ").strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].lstrip("> ").strip().strip("|").split("|")])
                i += 1
            out.append("")
            for h in header:
                out.append(f"**{h}**")
            out.append("")
            for r in rows:
                out.append("- " + "；".join(
                    f"**{h}**：{v}" if k == 0 else f"{h} {v}"
                    for k, (h, v) in enumerate(zip(header, r))))
            out.append("")
            continue
        out.append(ln)
        i += 1
    return "\n".join(out)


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

    # 文字作答区：直接追加到题面那个 markdown 单元格末尾（题干原文保留，作答紧跟其后）
    inserted = 0
    for marker, text in TEXT_ANSWERS.items():
        target = None
        for c in nb.cells:
            if c.cell_type == "markdown" and marker in "".join(c.source):
                target = c
                break
        if target is None:
            raise SystemExit(f"未找到文字作答区对应的 markdown：{marker[:30]}…")
        original = "".join(target.source).rstrip()
        # 题干的提示语本身是一个引用块（> 开头），作答续写在同一引用块内，
        # 使作答落在该区块范围内，而不是另起一个段落。
        text = _tables_to_lists(text)
        quoted = "\n".join(("> " + ln if ln.strip() else ">") for ln in text.split("\n"))
        target.source = original + "\n" + quoted + "\n"
        inserted += 1
    print(f"已填写文字作答区 {inserted} 处")

    nbf.write(nb, TARGET)
    print(f"已生成 {TARGET}")


if __name__ == "__main__":
    build()
