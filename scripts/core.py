"""第三题　核心计算模块。

被 Notebook 按题号顺序调用。所有处理规则与 `CLAUDE.md` 一一对应。

关键口径（来自题面，不可改）：
1. 证券代码统一为 6 位字符串；三个数值列转 float；**本步只读取与转换，不填补不删除**。
2. 月度连续性检查时，每只股票的首条记录没有上月观测，不计入不连续记录。
3. 月度网格补齐后，在每只股票内部按时间顺序前向填充；期初无法填充的保留缺失。
4. 阶段累积收益窗口含两端，历史不足或窗口内有缺失则保留空值。
5. 多空组合按 25%/75% 分位数分组，等权，H-L = 高组 − 低组，组空则留空。
6. 四条 H-L 序列按月份并集对齐；累计收益缺失月份留空。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("data")
OUTPUT = Path("outputs")
OUTPUT.mkdir(exist_ok=True)

# 四个阶段累积收益窗口：(a, b)，a、b 为正数幅度，窗口为 t-a 至 t-b（含两端），共 a-b+1 个月
# R(-3,-1)  = t-3 至 t-1   近 3 个月
# R(-6,-1)  = t-6 至 t-1   近 6 个月
# R(-12,-7) = t-12 至 t-7，跳过最近 6 个月后观察更早 6 个月的阶段收益
# R(-36,-25)= t-36 至 t-25 长期动量
WINDOWS = [(3, 1), (6, 1), (12, 7), (36, 25)]
WINDOW_LABELS = {(3, 1): "R(-3,-1)", (6, 1): "R(-6,-1)",
                  (12, 7): "R(-12,-7)", (36, 25): "R(-36,-25)"}


def _to_float(series: pd.Series) -> pd.Series:
    """转 float：去千分位逗号；无法转换的（如 &、$、#）记为缺失，不填 0。"""
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(",", "", regex=False)
        .replace({"nan": np.nan, "None": np.nan, "": np.nan, "#": np.nan,
                  "&": np.nan, "$": np.nan})
    )
    return pd.to_numeric(cleaned, errors="coerce").astype(float)


def read_stock_ret_val(path: Path | None = None) -> pd.DataFrame:
    """读取原始 Excel 为 DataFrame `stock_ret_val`。

    只做读取与类型转换，不填补、不删除缺失值。
    """
    path = path or (DATA / "4_stock_return_value.xlsx")
    df = pd.read_excel(path, sheet_name=0)
    df = df.copy()
    df["证券代码"] = df["证券代码"].astype(str).str.strip().str.zfill(6)
    df["交易月份"] = df["交易月份"].astype(int)
    df["月个股流通市值"] = _to_float(df["月个股流通市值"])
    df["月个股总市值"] = _to_float(df["月个股总市值"])
    df["回报率"] = _to_float(df["回报率"])
    return df[["证券代码", "交易月份", "月个股流通市值", "月个股总市值", "回报率"]]


def month_to_period(m: int) -> pd.Period:
    """200201 -> Period('2002-01')。"""
    return pd.Period(year=int(m) // 100, month=int(m) % 100, freq="M")


def period_to_month(p: pd.Period) -> int:
    """Period('2002-01') -> 200201。"""
    return p.year * 100 + p.month


def check_month_continuity(df: pd.DataFrame) -> pd.DataFrame:
    """检查每只股票交易月份是否连续，返回不连续的记录明细。

    每只股票的首条记录没有上月观测，不计入不连续记录。
    """
    work = df.copy()
    work["_period"] = work["交易月份"].map(month_to_period)
    work = work.sort_values(["证券代码", "_period"]).reset_index(drop=True)

    # 与上一条记录的月份差（每只股票第一条为 NaT，不计入）
    work["_prev_period"] = work.groupby("证券代码", sort=False)["_period"].shift(1)
    # Period 相减得到月份差；NaT 参与运算会溢出，须先转成可空整数
    gap = (work["_period"] - work["_prev_period"])
    work["_gap"] = pd.array(
        [x.n if pd.notna(x) else None for x in gap], dtype="Float64"
    ).astype(float)

    discontinuous = work[work["_gap"].notnull() & (work["_gap"] != 1)].copy()
    discontinuous["与上月间隔(月)"] = discontinuous["_gap"]
    discontinuous = discontinuous[
        ["证券代码", "交易月份", "月个股流通市值", "月个股总市值", "回报率",
         "与上月间隔(月)"]
    ].reset_index(drop=True)
    return discontinuous


def build_month_grid(df: pd.DataFrame) -> pd.DataFrame:
    """为每只股票补齐从最早到最晚月份的完整月度网格，并按代码+月份升序。

    补齐产生的缺失在每只股票内部按时间顺序前向填充（ffill）；
    期初无法前向填充的缺失值保留。
    """
    work = df.copy()
    work["_period"] = work["交易月份"].map(month_to_period)
    work = work.sort_values(["证券代码", "_period"])

    # 向量化构造月度网格：
    # 1) 全局月份轴 × 全部股票代码的笛卡尔积
    all_months = pd.period_range(work["_period"].min(), work["_period"].max(), freq="M")
    codes = work["证券代码"].unique()
    grid = pd.MultiIndex.from_product(
        [codes, all_months], names=["证券代码", "_period"]
    ).to_frame(index=False)

    # 2) 每只股票只保留自己最早月到最晚月的区间
    bounds = (work.groupby("证券代码", sort=False)["_period"]
                 .agg(["min", "max"])
                 .rename(columns={"min": "_lo", "max": "_hi"}))
    grid = grid.merge(bounds, on="证券代码", how="left")
    grid = grid[(grid["_period"] >= grid["_lo"]) & (grid["_period"] <= grid["_hi"])]
    grid = grid.drop(columns=["_lo", "_hi"])

    # 3) 左连接原始数据，缺失月份自然为 NaN
    out = grid.merge(work, on=["证券代码", "_period"], how="left")
    out["交易月份"] = out["_period"].map(period_to_month)
    out = out.drop(columns=["_period"])

    # 在每只股票内部按时间顺序前向填充
    out = out.sort_values(["证券代码", "交易月份"]).reset_index(drop=True)
    for col in ["月个股流通市值", "月个股总市值", "回报率"]:
        out[col] = out.groupby("证券代码", sort=False)[col].ffill()

    return out[["证券代码", "交易月份", "月个股流通市值", "月个股总市值", "回报率"]]


def filter_min_observations(df: pd.DataFrame, min_obs: int = 36) -> pd.DataFrame:
    """筛选出至少拥有 min_obs 个非缺失回报率观测值的股票。"""
    counts = df.groupby("证券代码")["回报率"].apply(lambda s: s.notna().sum())
    keep = counts[counts >= min_obs].index
    return df[df["证券代码"].isin(keep)].copy().reset_index(drop=True)


def add_stage_returns(df: pd.DataFrame) -> pd.DataFrame:
    """计算四个阶段累积收益。

    $R_{i,t}(-a,-b)=\\prod_{j=t-a}^{t-b}(1+r_{i,j})-1$

    窗口含两端共 a-b+1 个月；历史不足或窗口内有缺失则保留空值。
    """
    out = df.copy()
    out = out.sort_values(["证券代码", "交易月份"]).reset_index(drop=True)

    for a, b in WINDOWS:
        # a、b 为正数幅度，窗口 = t-a 至 t-b（含两端），长度 a-b+1 个月
        n = a - b + 1
        label = WINDOW_LABELS[(a, b)]
        g = out.groupby("证券代码", sort=False)["回报率"]
        # shift(k) 取"往前 k 期"的值：t-b 对应 shift(b)，t-a 对应 shift(a)。
        # 依次取 shift(b) … shift(a)，共 n 期，全部是历史值，不含未来信息。
        rolled = pd.concat(
            [g.shift(b + k) for k in range(n)], axis=1
        )
        rolled.columns = [f"_w{k}" for k in range(n)]
        # 窗口内必须每一期都有观测，否则保留空值
        valid = rolled.notna().all(axis=1)
        prod = (1.0 + rolled).prod(axis=1, min_count=n) - 1.0
        out[label] = prod.where(valid)
    return out


def build_hl_portfolios(df: pd.DataFrame) -> pd.DataFrame:
    """按四个指标分别构建月度高减低组合，返回 hl_ports_df。

    - 剔除当前指标、交易月份、证券代码、回报率任一缺失的行
    - 每月按 25%/75% 分位数（线性插值）分低中高 3 组
    - 组内等权，组收益为组内当月回报率算术平均
    - H-L = 高组 − 低组；高组或低组为空则留空
    - 四条序列按月份并集对齐
    """
    work = df.copy()
    work["_period"] = work["交易月份"].map(month_to_period)

    series = {}
    for (a, b) in WINDOWS:
        label = WINDOW_LABELS[(a, b)]
        sub = work.dropna(subset=[label, "交易月份", "证券代码", "回报率"]).copy()
        rows = []
        for per, g in sub.groupby("_period", sort=True):
            q25 = g[label].quantile(0.25, interpolation="linear")
            q75 = g[label].quantile(0.75, interpolation="linear")
            low = g[g[label] <= q25]
            high = g[g[label] > q75]
            if low.empty or high.empty:
                rows.append({"_period": per, "hl": np.nan,
                             "n_low": len(low), "n_high": len(high),
                             "n_total": len(g)})
                continue
            low_ret = low["回报率"].mean()
            high_ret = high["回报率"].mean()
            rows.append({"_period": per, "hl": high_ret - low_ret,
                         "n_low": len(low), "n_high": len(high),
                         "n_total": len(g)})
        s = pd.DataFrame(rows).set_index("_period")
        s["_label"] = label
        series[label] = s

    hl_ports_df = pd.DataFrame(index=sorted(set().union(*[set(s.index) for s in series.values()])))
    hl_ports_df.index.name = "交易月份"
    for label, s in series.items():
        col = s.reindex(hl_ports_df.index)
        hl_ports_df[f"{label} H-L"] = col["hl"].values
        hl_ports_df[f"{label} n_low"] = col["n_low"].values
        hl_ports_df[f"{label} n_high"] = col["n_high"].values
        hl_ports_df[f"{label} n_total"] = col["n_total"].values
    return hl_ports_df


def cumulative_from_hl(hl: pd.Series) -> pd.Series:
    """由 H-L 月度收益计算累计收益：各自首个有值月份起，1+r 连乘减 1；缺失月留空。"""
    out = pd.Series(np.nan, index=hl.index, dtype=float)
    valid = hl.dropna()
    if valid.empty:
        return out
    cum = (1.0 + valid).cumprod() - 1.0
    out.loc[cum.index] = cum.values
    return out
