"""
섀넌의 도깨비 (Shannon's Demon) 전략 vs 바이앤홀드 비교
======================================================
기간: 2020년 1월 ~ 현재
대상: S&P500, KOSPI
전략:
  - 바이앤홀드: 초기에 전액 매수 후 보유
  - 섀넌의 도깨비: 주식 70% / 현금 30%, 격주 금요일 리밸런싱

데이터 우선순위:
  1. yfinance (인터넷 연결 시)
  2. 로컬 CSV (data/SP500.csv, data/KOSPI.csv)
  3. GBM 합성 데이터 (데모 목적)
"""

import os
import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")          # GUI 없는 환경에서도 동작
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.gridspec import GridSpec
import warnings

warnings.filterwarnings("ignore")

# ── 설정 ──────────────────────────────────────────────────────────────────────
START_DATE      = "2020-01-01"
END_DATE        = pd.Timestamp.today().strftime("%Y-%m-%d")
INITIAL_CAPITAL = 10_000        # 단위 무관 (비율 비교)
STOCK_RATIO     = 0.70
CASH_RATIO      = 0.30
REBAL_WEEKS     = 2             # 격주

# S&P500 / KOSPI 의 역사적 연간 수익률·변동성 (GBM 파라미터)
MARKET_PARAMS = {
    "S&P500": {
        "ticker":   "^GSPC",
        "csv":      "data/SP500.csv",
        "mu":       0.12,       # 연간 기대수익률
        "sigma":    0.18,       # 연간 변동성
        "color_bh": "#1f77b4",
        "color_sd": "#ff7f0e",
    },
    "KOSPI": {
        "ticker":   "^KS11",
        "csv":      "data/KOSPI.csv",
        "mu":       0.08,
        "sigma":    0.20,
        "color_bh": "#2ca02c",
        "color_sd": "#d62728",
    },
}


# ── 데이터 로드 ───────────────────────────────────────────────────────────────

def load_yfinance(ticker: str, start: str, end: str) -> pd.Series | None:
    """yfinance로 종가 데이터를 불러온다."""
    try:
        import yfinance as yf
        raw = yf.download(ticker, start=start, end=end,
                          auto_adjust=True, progress=False)
        if raw.empty:
            return None
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        return raw["Close"].dropna()
    except Exception:
        return None


def load_csv(path: str) -> pd.Series | None:
    """CSV 파일(Date, Close 열)에서 종가를 불러온다."""
    if not os.path.exists(path):
        return None
    try:
        df = pd.read_csv(path, parse_dates=["Date"], index_col="Date")
        return df["Close"].dropna()
    except Exception:
        return None


def generate_gbm(mu: float, sigma: float, start: str, end: str,
                 seed: int = 42) -> pd.Series:
    """기하 브라운 운동(GBM)으로 합성 주가를 생성한다."""
    dates = pd.bdate_range(start=start, end=end)   # 영업일
    n = len(dates)
    rng = np.random.default_rng(seed)
    dt = 1 / 252
    # 로그 정규 수익률
    log_ret = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * rng.standard_normal(n)
    prices = 100.0 * np.exp(np.cumsum(log_ret))
    return pd.Series(prices, index=dates, name="Close")


def get_prices(cfg: dict, start: str, end: str, market_name: str) -> tuple[pd.Series, str]:
    """우선순위에 따라 종가 데이터를 반환한다. (데이터, 출처) 튜플."""
    # 1. yfinance
    prices = load_yfinance(cfg["ticker"], start, end)
    if prices is not None and len(prices) > 50:
        return prices, "yfinance"

    # 2. 로컬 CSV
    prices = load_csv(cfg["csv"])
    if prices is not None and len(prices) > 50:
        mask = (prices.index >= start) & (prices.index <= end)
        return prices[mask], f"CSV ({cfg['csv']})"

    # 3. GBM 합성 데이터
    prices = generate_gbm(cfg["mu"], cfg["sigma"], start, end,
                          seed=hash(market_name) % (2**31))
    return prices, "GBM 합성 데이터 (데모)"


# ── 전략 구현 ─────────────────────────────────────────────────────────────────

def biweekly_fridays(index: pd.DatetimeIndex) -> set:
    fridays = index[index.dayofweek == 4]
    return set(fridays[::REBAL_WEEKS])


def run_buy_and_hold(prices: pd.Series) -> pd.Series:
    shares = INITIAL_CAPITAL / prices.iloc[0]
    return (shares * prices).rename("바이앤홀드")


def run_shannons_demon(prices: pd.Series) -> pd.Series:
    rebal_set = biweekly_fridays(prices.index)
    shares    = INITIAL_CAPITAL * STOCK_RATIO / prices.iloc[0]
    cash      = INITIAL_CAPITAL * CASH_RATIO
    values    = []

    for date, price in prices.items():
        total = shares * price + cash
        if date in rebal_set:
            shares = total * STOCK_RATIO / price
            cash   = total * CASH_RATIO
        values.append(shares * price + cash)

    return pd.Series(values, index=prices.index, name="섀넌의 도깨비")


# ── 성과 지표 ─────────────────────────────────────────────────────────────────

def metrics(portfolio: pd.Series) -> dict:
    ret   = portfolio.pct_change().dropna()
    years = (portfolio.index[-1] - portfolio.index[0]).days / 365.25
    cagr  = (portfolio.iloc[-1] / portfolio.iloc[0]) ** (1 / years) - 1
    vol   = ret.std() * np.sqrt(252)
    sharpe = ret.mean() * 252 / (ret.std() * np.sqrt(252))
    dd     = (portfolio / portfolio.cummax() - 1).min()

    return {
        "총 수익률":       f"{(portfolio.iloc[-1]/portfolio.iloc[0]-1)*100:.1f}%",
        "CAGR":            f"{cagr*100:.1f}%",
        "연간 변동성":     f"{vol*100:.1f}%",
        "샤프지수":        f"{sharpe:.3f}",
        "최대 낙폭 (MDD)": f"{dd*100:.1f}%",
    }


def norm(s: pd.Series) -> pd.Series:
    return s / s.iloc[0] * 100


# ── 차트 ─────────────────────────────────────────────────────────────────────

def plot_all(results: dict):
    n = len(results)
    fig = plt.figure(figsize=(16, 5 * n + 4))
    fig.suptitle(
        f"바이앤홀드 vs 섀넌의 도깨비 (주식 {int(STOCK_RATIO*100)}% / 현금 {int(CASH_RATIO*100)}%, 격주 금요일 리밸런싱)\n"
        f"기간: {START_DATE} ~ {END_DATE}",
        fontsize=14, fontweight="bold", y=1.01,
    )
    gs = GridSpec(3, n, figure=fig, hspace=0.55, wspace=0.35)

    for col, (market_name, data) in enumerate(results.items()):
        bh, sd, source, cfg = data["bh"], data["sd"], data["source"], data["cfg"]

        # ── 누적 수익률 ───────────────────────────────────────────────────────
        ax1 = fig.add_subplot(gs[0, col])
        ax1.plot(norm(bh), label="바이앤홀드",    color=cfg["color_bh"], lw=1.5)
        ax1.plot(norm(sd), label="섀넌의 도깨비", color=cfg["color_sd"], lw=1.5, ls="--")
        ax1.set_title(f"{market_name}\n누적 수익률 (초기=100)\n[{source}]", fontsize=10)
        ax1.set_ylabel("포트폴리오 가치")
        ax1.legend(fontsize=9)
        ax1.grid(alpha=0.3)

        # ── 초과 성과 ─────────────────────────────────────────────────────────
        ax2 = fig.add_subplot(gs[1, col])
        excess = norm(sd) - norm(bh)
        ax2.fill_between(excess.index, excess, 0,
                         where=(excess >= 0), color=cfg["color_sd"], alpha=0.5, label="섀넌 우위")
        ax2.fill_between(excess.index, excess, 0,
                         where=(excess < 0),  color=cfg["color_bh"], alpha=0.5, label="바이앤홀드 우위")
        ax2.axhline(0, color="black", lw=0.8)
        ax2.set_title(f"{market_name}\n초과 성과 (섀넌 − 바이앤홀드)", fontsize=10)
        ax2.set_ylabel("초과 성과 포인트")
        ax2.legend(fontsize=9)
        ax2.grid(alpha=0.3)

        # ── 낙폭 ─────────────────────────────────────────────────────────────
        ax3 = fig.add_subplot(gs[2, col])
        dd_bh = (bh / bh.cummax() - 1) * 100
        dd_sd = (sd / sd.cummax() - 1) * 100
        ax3.fill_between(dd_bh.index, dd_bh, 0, color=cfg["color_bh"], alpha=0.4, label="바이앤홀드")
        ax3.fill_between(dd_sd.index, dd_sd, 0, color=cfg["color_sd"], alpha=0.4, label="섀넌의 도깨비", linestyle="--")
        ax3.set_title(f"{market_name}\n낙폭 (Drawdown)", fontsize=10)
        ax3.set_ylabel("낙폭 (%)")
        ax3.legend(fontsize=9)
        ax3.grid(alpha=0.3)

    plt.savefig("strategy_comparison.png", dpi=150, bbox_inches="tight")
    print("\n차트 저장 완료 → strategy_comparison.png")


# ── 메인 ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 65)
    print("  섀넌의 도깨비 vs 바이앤홀드 전략 비교")
    print(f"  기간: {START_DATE} ~ {END_DATE}")
    print(f"  리밸런싱: 격주 금요일  |  비중: 주식 {int(STOCK_RATIO*100)}% / 현금 {int(CASH_RATIO*100)}%")
    print("=" * 65)

    results = {}

    for market_name, cfg in MARKET_PARAMS.items():
        prices, source = get_prices(cfg, START_DATE, END_DATE, market_name)
        print(f"\n[{market_name}] 데이터 출처: {source}")
        print(f"  기간: {prices.index[0].date()} ~ {prices.index[-1].date()}  ({len(prices)} 거래일)")

        bh = run_buy_and_hold(prices)
        sd = run_shannons_demon(prices)

        m_bh = metrics(bh)
        m_sd = metrics(sd)

        # 지표 출력
        print(f"\n  {'지표':<20} {'바이앤홀드':>14} {'섀넌의 도깨비':>14}")
        print("  " + "─" * 50)
        for k in m_bh:
            print(f"  {k:<20} {m_bh[k]:>14} {m_sd[k]:>14}")

        results[market_name] = {"bh": bh, "sd": sd, "source": source, "cfg": cfg}

    plot_all(results)
    print("\n완료.")


if __name__ == "__main__":
    main()
