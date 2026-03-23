import json
import re
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="투자 도우미",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------
# 1번 프로젝트: 매수 타이밍 도우미
# -----------------------------------
WATCHLIST = [
    ("엔비디아", "NVDA"),
    ("알파벳 A", "GOOGL"),
    ("애플", "AAPL"),
    ("알파벳 C", "GOOG"),
    ("마이크로소프트", "MSFT"),
    ("아마존", "AMZN"),
    ("메타", "META"),
    ("브로드컴", "AVGO"),
    ("테슬라", "TSLA"),
    ("월마트", "WMT"),
    ("ASML", "ASML"),
    ("마이크론", "MU"),
    ("코스트코", "COST"),
    ("넷플릭스", "NFLX"),
    ("팔란티어", "PLTR"),
    ("AMD", "AMD"),
    ("시스코", "CSCO"),
    ("램리서치", "LRCX"),
    ("어플라이드 머티리얼즈", "AMAT"),
    ("T-모바일", "TMUS"),
    ("린데", "LIN"),
    ("인텔", "INTC"),
    ("펩시코", "PEP"),
    ("KLA", "KLAC"),
    ("암젠", "AMGN"),
    ("길리어드", "GILD"),
    ("텍사스 인스트루먼트", "TXN"),
    ("인튜이티브 서지컬", "ISRG"),
    ("쇼피파이", "SHOP"),
    ("아날로그 디바이시스", "ADI"),
    ("앱러빈", "APP"),
    ("허니웰", "HON"),
    ("ARM", "ARM"),
    ("퀄컴", "QCOM"),
    ("부킹홀딩스", "BKNG"),
    ("PDD", "PDD"),
    ("팔로알토 네트웍스", "PANW"),
    ("인튜이트", "INTU"),
    ("버텍스 파마슈티컬스", "VRTX"),
    ("CME 그룹", "CME"),
    ("사노피", "SNY"),
    ("스타벅스", "SBUX"),
    ("샌디스크", "SNDK"),
    ("컴캐스트", "CMCSA"),
    ("크라우드스트라이크", "CRWD"),
    ("컨스텔레이션 에너지", "CEG"),
    ("어도비", "ADBE"),
    ("웨스턴 디지털", "WDC"),
    ("에퀴닉스", "EQIX"),
    ("시게이트", "STX"),
]

# -----------------------------------
# 2번 프로젝트: 배당률 관점 페이지
# ProShares NOBL holdings 기준으로 정리한 2026 배당귀족주
# -----------------------------------
DIVIDEND_ARISTOCRATS = [
    {"name": "The Coca-Cola Co.", "ticker": "KO", "yf_ticker": "KO", "sector": "Consumer Staples", "years": 63},
    {"name": "Colgate-Palmolive Co.", "ticker": "CL", "yf_ticker": "CL", "sector": "Consumer Staples", "years": 63},
    {"name": "Dover Corp.", "ticker": "DOV", "yf_ticker": "DOV", "sector": "Industrials", "years": 63},
    {"name": "Emerson Electric Co.", "ticker": "EMR", "yf_ticker": "EMR", "sector": "Industrials", "years": 63},
    {"name": "Genuine Parts Co.", "ticker": "GPC", "yf_ticker": "GPC", "sector": "Consumer Discretionary", "years": 63},
    {"name": "Johnson & Johnson", "ticker": "JNJ", "yf_ticker": "JNJ", "sector": "Health Care", "years": 63},
    {"name": "The Procter & Gamble Co.", "ticker": "PG", "yf_ticker": "PG", "sector": "Consumer Staples", "years": 63},
    {"name": "Nordson Corp.", "ticker": "NDSN", "yf_ticker": "NDSN", "sector": "Industrials", "years": 60},
    {"name": "Stanley Black & Decker, Inc.", "ticker": "SWK", "yf_ticker": "SWK", "sector": "Industrials", "years": 58},
    {"name": "Hormel Foods Corp.", "ticker": "HRL", "yf_ticker": "HRL", "sector": "Consumer Staples", "years": 57},
    {"name": "Becton, Dickinson and Co.", "ticker": "BDX", "yf_ticker": "BDX", "sector": "Health Care", "years": 54},
    {"name": "Illinois Tool Works Inc.", "ticker": "ITW", "yf_ticker": "ITW", "sector": "Industrials", "years": 54},
    {"name": "PPG Industries, Inc.", "ticker": "PPG", "yf_ticker": "PPG", "sector": "Materials", "years": 54},
    {"name": "Target Corp.", "ticker": "TGT", "yf_ticker": "TGT", "sector": "Consumer Staples", "years": 54},
    {"name": "W.W. Grainger, Inc.", "ticker": "GWW", "yf_ticker": "GWW", "sector": "Industrials", "years": 54},
    {"name": "Abbott Laboratories", "ticker": "ABT", "yf_ticker": "ABT", "sector": "Health Care", "years": 53},
    {"name": "AbbVie Inc.", "ticker": "ABBV", "yf_ticker": "ABBV", "sector": "Health Care", "years": 53},
    {"name": "Federal Realty Investment Trust", "ticker": "FRT", "yf_ticker": "FRT", "sector": "Real Estate", "years": 53},
    {"name": "Kimberly-Clark Corp.", "ticker": "KMB", "yf_ticker": "KMB", "sector": "Consumer Staples", "years": 53},
    {"name": "PepsiCo, Inc.", "ticker": "PEP", "yf_ticker": "PEP", "sector": "Consumer Staples", "years": 53},
    {"name": "Nucor Corp.", "ticker": "NUE", "yf_ticker": "NUE", "sector": "Materials", "years": 52},
    {"name": "S&P Global Inc.", "ticker": "SPGI", "yf_ticker": "SPGI", "sector": "Financials", "years": 52},
    {"name": "Archer-Daniels-Midland Co.", "ticker": "ADM", "yf_ticker": "ADM", "sector": "Consumer Staples", "years": 51},
    {"name": "Automatic Data Processing, Inc.", "ticker": "ADP", "yf_ticker": "ADP", "sector": "Industrials", "years": 51},
    {"name": "Consolidated Edison, Inc.", "ticker": "ED", "yf_ticker": "ED", "sector": "Utilities", "years": 51},
    {"name": "Lowe's Companies, Inc.", "ticker": "LOW", "yf_ticker": "LOW", "sector": "Consumer Discretionary", "years": 51},
    {"name": "The Clorox Co.", "ticker": "CLX", "yf_ticker": "CLX", "sector": "Consumer Staples", "years": 49},
    {"name": "McDonald's Corp.", "ticker": "MCD", "yf_ticker": "MCD", "sector": "Consumer Discretionary", "years": 49},
    {"name": "Pentair plc", "ticker": "PNR", "yf_ticker": "PNR", "sector": "Industrials", "years": 49},
    {"name": "Walmart Inc.", "ticker": "WMT", "yf_ticker": "WMT", "sector": "Consumer Staples", "years": 49},
    {"name": "Medtronic plc", "ticker": "MDT", "yf_ticker": "MDT", "sector": "Health Care", "years": 48},
    {"name": "The Sherwin-Williams Co.", "ticker": "SHW", "yf_ticker": "SHW", "sector": "Materials", "years": 46},
    {"name": "Sysco Corp.", "ticker": "SYY", "yf_ticker": "SYY", "sector": "Consumer Staples", "years": 45},
    {"name": "Franklin Resources, Inc.", "ticker": "BEN", "yf_ticker": "BEN", "sector": "Financials", "years": 44},
    {"name": "Aflac Inc.", "ticker": "AFL", "yf_ticker": "AFL", "sector": "Financials", "years": 43},
    {"name": "Air Products and Chemicals, Inc.", "ticker": "APD", "yf_ticker": "APD", "sector": "Materials", "years": 43},
    {"name": "Cincinnati Financial Corp.", "ticker": "CINF", "yf_ticker": "CINF", "sector": "Financials", "years": 43},
    {"name": "Exxon Mobil Corp.", "ticker": "XOM", "yf_ticker": "XOM", "sector": "Energy", "years": 43},
    {"name": "Amcor plc", "ticker": "AMCR", "yf_ticker": "AMCR", "sector": "Materials", "years": 42},
    {"name": "Brown-Forman Corp.", "ticker": "BF.B", "yf_ticker": "BF-B", "sector": "Consumer Staples", "years": 41},
    {"name": "Cintas Corp.", "ticker": "CTAS", "yf_ticker": "CTAS", "sector": "Industrials", "years": 41},
    {"name": "Ecolab Inc.", "ticker": "ECL", "yf_ticker": "ECL", "sector": "Materials", "years": 40},
    {"name": "McCormick & Co., Inc.", "ticker": "MKC", "yf_ticker": "MKC", "sector": "Consumer Staples", "years": 40},
    {"name": "T. Rowe Price Group, Inc.", "ticker": "TROW", "yf_ticker": "TROW", "sector": "Financials", "years": 39},
    {"name": "Atmos Energy Corp.", "ticker": "ATO", "yf_ticker": "ATO", "sector": "Utilities", "years": 38},
    {"name": "Cardinal Health, Inc.", "ticker": "CAH", "yf_ticker": "CAH", "sector": "Health Care", "years": 38},
    {"name": "Chevron Corp.", "ticker": "CVX", "yf_ticker": "CVX", "sector": "Energy", "years": 38},
    {"name": "General Dynamics Corp.", "ticker": "GD", "yf_ticker": "GD", "sector": "Industrials", "years": 34},
    {"name": "A. O. Smith Corp.", "ticker": "AOS", "yf_ticker": "AOS", "sector": "Industrials", "years": 33},
    {"name": "Linde plc", "ticker": "LIN", "yf_ticker": "LIN", "sector": "Materials", "years": 33},
    {"name": "Roper Technologies, Inc.", "ticker": "ROP", "yf_ticker": "ROP", "sector": "Information Technology", "years": 33},
    {"name": "West Pharmaceutical Services, Inc.", "ticker": "WST", "yf_ticker": "WST", "sector": "Health Care", "years": 33},
    {"name": "Brown & Brown, Inc.", "ticker": "BRO", "yf_ticker": "BRO", "sector": "Financials", "years": 32},
    {"name": "Caterpillar Inc.", "ticker": "CAT", "yf_ticker": "CAT", "sector": "Industrials", "years": 32},
    {"name": "Chubb Limited", "ticker": "CB", "yf_ticker": "CB", "sector": "Financials", "years": 32},
    {"name": "Albemarle Corp.", "ticker": "ALB", "yf_ticker": "ALB", "sector": "Materials", "years": 31},
    {"name": "Essex Property Trust, Inc.", "ticker": "ESS", "yf_ticker": "ESS", "sector": "Real Estate", "years": 31},
    {"name": "Expeditors International of Washington, Inc.", "ticker": "EXPD", "yf_ticker": "EXPD", "sector": "Industrials", "years": 31},
    {"name": "Realty Income Corp.", "ticker": "O", "yf_ticker": "O", "sector": "Real Estate", "years": 31},
    {"name": "International Business Machines Corp.", "ticker": "IBM", "yf_ticker": "IBM", "sector": "Information Technology", "years": 30},
    {"name": "NextEra Energy, Inc.", "ticker": "NEE", "yf_ticker": "NEE", "sector": "Utilities", "years": 30},
    {"name": "Church & Dwight Co., Inc.", "ticker": "CHD", "yf_ticker": "CHD", "sector": "Consumer Staples", "years": 29},
    {"name": "C.H. Robinson Worldwide, Inc.", "ticker": "CHRW", "yf_ticker": "CHRW", "sector": "Industrials", "years": 28},
    {"name": "Kenvue Inc.", "ticker": "KVUE", "yf_ticker": "KVUE", "sector": "Consumer Staples", "years": 28},
    {"name": "The J.M. Smucker Co.", "ticker": "SJM", "yf_ticker": "SJM", "sector": "Consumer Staples", "years": 28},
    {"name": "Fastenal Co.", "ticker": "FAST", "yf_ticker": "FAST", "sector": "Industrials", "years": 27},
    {"name": "Erie Indemnity Co.", "ticker": "ERIE", "yf_ticker": "ERIE", "sector": "Financials", "years": 26},
    {"name": "Eversource Energy", "ticker": "ES", "yf_ticker": "ES", "sector": "Utilities", "years": 26},
    {"name": "FactSet Research Systems Inc.", "ticker": "FDS", "yf_ticker": "FDS", "sector": "Financials", "years": 26},
]

COVID_START = "2020-02-19"
COVID_END = "2020-03-24"  # 03-23 포함
GFC_START = "2007-10-09"
GFC_END = "2009-03-10"    # 2009-03-09 포함
FRANKFURTER_BASE = "https://api.frankfurter.dev/v1"
FX_TICKERS = ["KRW=X", "USDKRW=X"]
DEFAULT_DIVIDEND_TAX = 15.4


# -----------------------------------
# 공용 유틸
# -----------------------------------
def safe_round(value, digits=2):
    if value is None or pd.isna(value):
        return None
    return round(float(value), digits)


def calc_drop_pct(current_price, high_price):
    if current_price in (None, 0) or high_price in (None, 0):
        return None
    return round((high_price - current_price) / high_price * 100, 1)


def calc_gap(current_drop, crisis_drop):
    if current_drop is None or crisis_drop is None:
        return None
    if pd.isna(current_drop) or pd.isna(crisis_drop):
        return None
    return round(crisis_drop - current_drop, 1)


def calc_progress(current_drop, crisis_drop):
    if current_drop is None or crisis_drop in (None, 0):
        return None
    if pd.isna(current_drop) or pd.isna(crisis_drop):
        return None
    return round(min((current_drop / crisis_drop) * 100, 100), 1)


def proximity_label(gap):
    if gap is None or pd.isna(gap):
        return "⚪ 데이터 없음"
    if gap <= 0:
        return "🔴 도달/초과"
    if gap <= 3:
        return "🟠 매우 근접"
    if gap <= 7:
        return "🟡 근접"
    if gap <= 12:
        return "🟢 조금 남음"
    return "⚪ 아직 멂"


def drop_band(drop):
    if drop is None or pd.isna(drop):
        return "⚪ 데이터 없음"
    if drop >= 40:
        return "🔴 40%+"
    if drop >= 30:
        return "🟠 30%+"
    if drop >= 20:
        return "🟡 20%+"
    if drop >= 10:
        return "🟢 10%+"
    return "⚪ 10% 미만"


def fmt_money(x):
    if x is None or pd.isna(x):
        return "-"
    return f"${x:,.2f}"


def fmt_pct(x):
    if x is None or pd.isna(x):
        return "-"
    return f"{x:.2f}%"


def fmt_pct_point(x):
    if x is None or pd.isna(x):
        return "-"
    return f"{x:.1f}%p"


def fmt_won(x):
    if x is None or pd.isna(x):
        return "-"
    return f"₩{x:,.0f}"


def normalize_fng_rating(label):
    if not label:
        return "-"

    rating_map = {
        "extreme fear": "극도의 공포",
        "fear": "공포",
        "neutral": "중립",
        "greed": "탐욕",
        "extreme greed": "극도의 탐욕",
    }
    label_lower = str(label).strip().lower()
    return rating_map.get(label_lower, str(label))


def extract_close_series(hist):
    if hist is None or len(hist) == 0:
        return pd.Series(dtype="float64")
    try:
        close = hist["Close"]
        if isinstance(close, pd.DataFrame):
            if close.shape[1] >= 1:
                close = close.iloc[:, 0]
        return pd.to_numeric(close, errors="coerce").dropna()
    except Exception:
        return pd.Series(dtype="float64")


def get_hist_series(hist_df, field, ticker):
    try:
        field_data = hist_df[field]
        if isinstance(field_data, pd.DataFrame):
            if ticker in field_data.columns:
                return pd.to_numeric(field_data[ticker], errors="coerce")
            return pd.Series(dtype="float64")
        return pd.to_numeric(field_data, errors="coerce")
    except Exception:
        return pd.Series(dtype="float64")


def calc_crisis_drop(hist_df, ticker):
    close_series = get_hist_series(hist_df, "Close", ticker).dropna()
    if close_series.empty:
        return None

    close_series = close_series.sort_index()
    running_peak = close_series.cummax()
    drawdown = (running_peak - close_series) / running_peak * 100
    max_drawdown = drawdown.max()

    if max_drawdown is None or pd.isna(max_drawdown):
        return None
    return round(float(max_drawdown), 1)


def get_market_cap_billion(ticker):
    market_cap = None
    try:
        tk = yf.Ticker(ticker)
        try:
            fi = tk.fast_info
            market_cap = fi.get("market_cap") if fi else None
        except Exception:
            market_cap = None

        if market_cap is None:
            try:
                info = tk.info
                market_cap = info.get("marketCap")
            except Exception:
                market_cap = None
    except Exception:
        market_cap = None

    if market_cap in (None, 0) or pd.isna(market_cap):
        return None
    return safe_round(market_cap / 1_000_000_000, 1)


def build_external_links(ticker):
    ticker_lower = str(ticker).lower()
    return {
        "TipRanks": f"https://www.tipranks.com/stocks/{ticker_lower}/forecast",
        "Stock Analysis Forecast": f"https://stockanalysis.com/stocks/{ticker_lower}/forecast/",
    }


def slugify_name(company_name):
    slug = company_name.lower()
    slug = slug.replace("&", "and")
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug


def build_dividend_links(display_ticker, yf_ticker, company_name):
    symbol_for_url = yf_ticker.lower()
    macro_name = slugify_name(company_name)
    return {
        "Stock Analysis": f"https://stockanalysis.com/stocks/{symbol_for_url}/dividend/",
        "Macrotrends": f"https://www.macrotrends.net/stocks/charts/{yf_ticker}/{macro_name}/dividend-yield-history",
        "Yahoo Finance": f"https://finance.yahoo.com/quote/{yf_ticker}",
    }


def sort_work_df(df, sort_key):
    if sort_key == "시가총액 순(숨김 정렬)":
        return df.sort_values(
            by=["정렬용 시가총액($B)", "기본순서"],
            ascending=[False, True],
            na_position="last",
        ).reset_index(drop=True)

    if sort_key == "팬데믹까지 남은 폭(가까운 순)":
        return df.sort_values(
            by=["팬데믹까지 남은 폭(%p)", "현재 하락률(%)"],
            ascending=[True, False],
            na_position="last",
        ).reset_index(drop=True)

    if sort_key == "2008 금융위기까지 남은 폭(가까운 순)":
        return df.sort_values(
            by=["금융위기까지 남은 폭(%p)", "현재 하락률(%)"],
            ascending=[True, False],
            na_position="last",
        ).reset_index(drop=True)

    if sort_key == "현재 하락률(큰 순)":
        return df.sort_values(
            by=["현재 하락률(%)", "팬데믹까지 남은 폭(%p)"],
            ascending=[False, True],
            na_position="last",
        ).reset_index(drop=True)

    if sort_key == "현재가(낮은 순)":
        return df.sort_values(by="현재가", ascending=True, na_position="last").reset_index(drop=True)

    return df.sort_values(by="기업명", ascending=True, na_position="last").reset_index(drop=True)


def sort_dividend_df(df, sort_key):
    if sort_key == "배당 매력도 높은 순":
        return df.sort_values(by=["배당 매력 점수", "배당률 갭(%p)", "현재 배당률(%)"], ascending=[False, False, False], na_position="last")
    if sort_key == "현재 배당률 높은 순":
        return df.sort_values(by=["현재 배당률(%)", "5년 평균 배당률(%)"], ascending=[False, False], na_position="last")
    if sort_key == "5년 평균 대비 상단 갭 큰 순":
        return df.sort_values(by=["배당률 갭(%p)", "현재 배당률(%)"], ascending=[False, False], na_position="last")
    if sort_key == "연속 배당성장 연수 높은 순":
        return df.sort_values(by=["연속 배당성장 연수", "현재 배당률(%)"], ascending=[False, False], na_position="last")
    if sort_key == "연간 배당금 높은 순":
        return df.sort_values(by=["연간 배당금(TTM,$)", "현재 배당률(%)"], ascending=[False, False], na_position="last")
    if sort_key == "현재가 낮은 순":
        return df.sort_values(by=["현재가", "현재 배당률(%)"], ascending=[True, False], na_position="last")
    return df.sort_values(by=["기업명"], ascending=[True], na_position="last")


def infer_payout_frequency(dividend_series):
    valid = dividend_series.dropna()
    valid = valid[valid > 0]
    if valid.empty:
        return "-"

    recent = valid[valid.index >= (valid.index.max() - pd.DateOffset(years=2))]
    count = len(recent)
    if count >= 18:
        return "월배당 가능성"
    if count >= 7:
        return "분기배당"
    if count >= 3:
        return "반기/비정기"
    return "연배당/비정기"


def calc_ttm_dividend(dividend_series, as_of_date=None):
    valid = dividend_series.dropna()
    valid = valid[valid > 0]
    if valid.empty:
        return None

    end_date = pd.Timestamp(as_of_date) if as_of_date is not None else pd.Timestamp(valid.index.max())
    start_date = end_date - pd.Timedelta(days=365)
    ttm = valid[(valid.index > start_date) & (valid.index <= end_date)].sum()
    if pd.isna(ttm):
        return None
    return float(ttm)


def build_ttm_yield_series(close_series, dividend_series, years=5):
    close_series = close_series.dropna().sort_index()
    dividend_series = dividend_series.dropna().sort_index()
    dividend_series = dividend_series[dividend_series > 0]

    if close_series.empty:
        return pd.Series(dtype="float64")

    cutoff = close_series.index.max() - pd.DateOffset(years=years)
    data = {}
    for dt, price in close_series.items():
        if pd.isna(price) or price == 0 or dt < cutoff:
            continue
        ttm = calc_ttm_dividend(dividend_series, as_of_date=dt)
        if ttm is None:
            continue
        data[dt] = float(ttm) / float(price) * 100

    return pd.Series(data, dtype="float64")


def build_yearly_dividend_table(close_series, dividend_series, years=5):
    close_series = close_series.dropna().sort_index()
    dividend_series = dividend_series.dropna().sort_index()
    dividend_series = dividend_series[dividend_series > 0]
    if close_series.empty:
        return pd.DataFrame(columns=["연도", "연간 배당금($)", "연말 종가($)", "연말 기준 배당률(%)"])

    latest_year = int(close_series.index.max().year)
    start_year = latest_year - years + 1
    rows = []
    for year in range(start_year, latest_year + 1):
        year_div = dividend_series[dividend_series.index.year == year].sum()
        year_close = close_series[close_series.index.year == year]
        close_value = float(year_close.iloc[-1]) if not year_close.empty else None
        year_yield = None
        if close_value not in (None, 0) and not pd.isna(year_div):
            year_yield = float(year_div) / close_value * 100
        rows.append(
            {
                "연도": year,
                "연간 배당금($)": safe_round(year_div, 4) if year_div is not None else None,
                "연말 종가($)": safe_round(close_value, 2),
                "연말 기준 배당률(%)": safe_round(year_yield, 2),
            }
        )
    return pd.DataFrame(rows)


def dividend_gap_label(gap):
    if gap is None or pd.isna(gap):
        return "⚪ 판단 보류"
    if gap >= 1.5:
        return "🟢 꽤 싸보임"
    if gap >= 0.5:
        return "🟡 약간 싸보임"
    if gap > -0.5:
        return "⚪ 평균 근처"
    if gap > -1.5:
        return "🟠 약간 비싸보임"
    return "🔴 꽤 비싸보임"


def compute_dividend_gap_scores(series):
    valid = series.dropna()
    if valid.empty:
        return pd.Series(index=series.index, dtype="float64")
    pct = valid.rank(method="average", pct=True) * 100
    scores = pct.reindex(series.index)
    return scores.round(0)


def build_gap_gauge_html(current_yield, avg_yield):
    if current_yield is None or avg_yield in (None, 0) or pd.isna(current_yield) or pd.isna(avg_yield):
        return "<div style='padding:10px 0;color:#888;'>게이지를 그리기 위한 데이터가 부족합니다.</div>"

    ratio = float(current_yield) / float(avg_yield)
    min_ratio = 0.5
    max_ratio = 1.5
    clipped = max(min(ratio, max_ratio), min_ratio)
    pos = (clipped - min_ratio) / (max_ratio - min_ratio) * 100
    current_text = f"{current_yield:.2f}%"
    avg_text = f"{avg_yield:.2f}%"
    ratio_text = f"{ratio*100:.0f}%"

    return f"""
    <div style='margin: 8px 0 16px 0;'>
      <div style='display:flex;justify-content:space-between;font-size:0.92rem;margin-bottom:6px;'>
        <span>가격 비싸보이는 구간</span>
        <span>가격 싸보이는 구간</span>
      </div>
      <div style='position:relative;height:18px;border-radius:999px;background:linear-gradient(90deg,#f87171 0%,#fbbf24 35%,#e5e7eb 50%,#86efac 75%,#22c55e 100%);'>
        <div style='position:absolute;left:50%;top:-7px;width:2px;height:32px;background:#334155;opacity:0.55;'></div>
        <div style='position:absolute;left:calc({pos}% - 8px);top:-6px;width:16px;height:30px;display:flex;align-items:center;justify-content:center;font-size:18px;'>▼</div>
      </div>
      <div style='display:flex;justify-content:space-between;font-size:0.86rem;margin-top:6px;color:#475569;'>
        <span>현재/평균 50%</span>
        <span>평균선 ({avg_text})</span>
        <span>현재/평균 150%</span>
      </div>
      <div style='margin-top:10px;padding:10px 12px;border:1px solid #e5e7eb;border-radius:12px;background:#fafafa;font-size:0.95rem;'>
        현재 배당률 <b>{current_text}</b> / 5년 평균 <b>{avg_text}</b> · 현재가 과거 평균 대비 <b>{ratio_text}</b> 수준의 배당률
      </div>
    </div>
    """


def enrich_dividend_scores(df):
    work = df.copy()
    work["갭 점수"] = compute_dividend_gap_scores(work["배당률 갭(%p)"])
    work["현재 배당률 점수"] = compute_dividend_gap_scores(work["현재 배당률(%)"])
    work["배당 성장 점수"] = compute_dividend_gap_scores(pd.to_numeric(work["연속 배당성장 연수"], errors="coerce"))

    gap_bonus = work["배당률 갭(%p)"].apply(
        lambda x: 8 if x is not None and not pd.isna(x) and x >= 1.5
        else (4 if x is not None and not pd.isna(x) and x >= 0.5 else 0)
    )

    raw_score = (
        work["갭 점수"].fillna(0) * 0.55
        + work["현재 배당률 점수"].fillna(0) * 0.30
        + work["배당 성장 점수"].fillna(0) * 0.15
        + gap_bonus
    )
    work["배당 매력 점수"] = raw_score.clip(lower=0, upper=100).round(0)
    work["배당 판단"] = work["배당률 갭(%p)"].apply(dividend_gap_label)
    return work


def dividend_score_badge(score):
    if score is None or pd.isna(score):
        return "⚪ 데이터 부족"
    if score >= 85:
        return "🔥 최상위"
    if score >= 70:
        return "🟢 매력적"
    if score >= 55:
        return "🟡 체크"
    if score >= 40:
        return "⚪ 보통"
    return "🟠 보수적 접근"


def pick_dividend_card_candidates(df, top_n=6):
    ranked = df.sort_values(
        by=["배당 매력 점수", "배당률 갭(%p)", "현재 배당률(%)"],
        ascending=[False, False, False],
        na_position="last",
    ).copy()

    positive_gap = ranked[ranked["배당률 갭(%p)"].fillna(-999) > 0].head(top_n)
    if len(positive_gap) >= top_n:
        return positive_gap.reset_index(drop=True)

    used = set(positive_gap["티커"].tolist())
    filler = ranked[~ranked["티커"].isin(used)].head(top_n - len(positive_gap))
    return pd.concat([positive_gap, filler], ignore_index=True)


def render_dividend_cards(df):
    card_df = pick_dividend_card_candidates(df, top_n=6)
    if card_df.empty:
        return

    st.subheader("배당 매력도 상위 카드")
    st.caption("현재 배당률이 과거 5년 평균보다 높은 종목을 우선 보여주고, 부족하면 점수 상위 종목으로 채웠습니다.")

    for start in range(0, len(card_df), 3):
        chunk = card_df.iloc[start:start+3]
        cols = st.columns(len(chunk))
        for col, (_, row) in zip(cols, chunk.iterrows()):
            with col:
                with st.container(border=True):
                    st.markdown(f"#### {row['티커']}")
                    st.caption(row["기업명"])
                    st.write(f"**{row['배당 판단']}** · {dividend_score_badge(row['배당 매력 점수'])}")

                    m1, m2 = st.columns(2)
                    with m1:
                        st.metric("현재 배당률", fmt_pct(row["현재 배당률(%)"]))
                    with m2:
                        st.metric("5년 평균 대비", fmt_pct_point(row["배당률 갭(%p)"]))

                    st.write(f"**현재가:** {fmt_money(row['현재가'])}")
                    st.write(f"**연간 배당금:** {fmt_money(row['연간 배당금(TTM,$)'])}")
                    score_value = 0 if pd.isna(row["배당 매력 점수"]) else int(row["배당 매력 점수"])
                    st.progress(score_value / 100)
                    st.caption(f"배당 매력 점수 {score_value}/100 · {row['섹터']}")

                    quick_label = f"{row['티커']} | {row['기업명']}"
                    if st.button("이 종목 보기", key=f"div_card_{row['티커']}", use_container_width=True):
                        st.session_state["div_selected_label"] = quick_label
                        st.rerun()



def pick_timing_card_candidates(df, mode="pandemic", top_n=6):
    work = df.copy()

    if mode == "pandemic":
        work = work[work["팬데믹까지 남은 폭(%p)"].notna()].copy()
        work = work.sort_values(
            by=["팬데믹까지 남은 폭(%p)", "현재 하락률(%)"],
            ascending=[True, False],
            na_position="last",
        )
    elif mode == "gfc":
        work = work[work["금융위기까지 남은 폭(%p)"].notna()].copy()
        work = work.sort_values(
            by=["금융위기까지 남은 폭(%p)", "현재 하락률(%)"],
            ascending=[True, False],
            na_position="last",
        )
    elif mode == "drop":
        work = work.sort_values(
            by=["현재 하락률(%)", "팬데믹까지 남은 폭(%p)"],
            ascending=[False, True],
            na_position="last",
        )
    else:
        return pd.DataFrame()

    return work.head(top_n).reset_index(drop=True)



def render_timing_cards_grid(df, mode="pandemic", top_n=6, section_key="timing"):
    if mode == "pandemic":
        title = "팬데믹 근접 카드"
        caption = "현재 하락률이 팬데믹 최대 낙폭에 얼마나 가까운지 빠르게 보는 카드입니다."
        gap_col = "팬데믹까지 남은 폭(%p)"
        progress_col = "팬데믹 달성률(%)"
        label_col = "팬데믹 근접도"
        gap_title = "팬데믹까지 남은 폭"
        progress_title = "팬데믹 달성률"
    elif mode == "gfc":
        title = "2008 금융위기 근접 카드"
        caption = "2008 금융위기 하락폭 기준으로 지금 위치를 보는 카드입니다."
        gap_col = "금융위기까지 남은 폭(%p)"
        progress_col = "금융위기 달성률(%)"
        label_col = "금융위기 근접도"
        gap_title = "2008까지 남은 폭"
        progress_title = "2008 달성률"
    else:
        title = "현재 낙폭 상위 카드"
        caption = "52주 최고가 대비 많이 눌린 종목을 먼저 보는 카드입니다."
        gap_col = "팬데믹까지 남은 폭(%p)"
        progress_col = "팬데믹 달성률(%)"
        label_col = "팬데믹 근접도"
        gap_title = "팬데믹까지 남은 폭"
        progress_title = "팬데믹 달성률"

    card_df = pick_timing_card_candidates(df, mode=mode, top_n=top_n)
    st.subheader(title)
    st.caption(caption)

    if card_df.empty:
        st.info("카드로 보여줄 데이터가 부족합니다.")
        return

    for start in range(0, len(card_df), 3):
        chunk = card_df.iloc[start:start+3]
        cols = st.columns(len(chunk))
        for col, (_, row) in zip(cols, chunk.iterrows()):
            with col:
                with st.container(border=True):
                    st.markdown(f"#### {row['티커']}")
                    st.caption(row["기업명"])
                    st.write(f"**{row[label_col]}** · {row['하락 상태']}")

                    m1, m2 = st.columns(2)
                    with m1:
                        st.metric("현재가", fmt_money(row["현재가"]))
                    with m2:
                        st.metric("현재 하락률", fmt_pct(row["현재 하락률(%)"]))

                    st.write(f"**{gap_title}:** {fmt_pct_point(row[gap_col])}")
                    progress_value = row[progress_col]
                    if progress_value is not None and not pd.isna(progress_value):
                        progress_float = max(0.0, min(float(progress_value), 100.0))
                        st.progress(progress_float / 100)
                        st.caption(f"{progress_title} {progress_float:.1f}%")
                    else:
                        st.caption(f"{progress_title} 데이터 없음")

                    st.write(
                        f"**30/40/50% 가격:** {fmt_money(row['30% 하락 가격'])} / "
                        f"{fmt_money(row['40% 하락 가격'])} / {fmt_money(row['50% 하락 가격'])}"
                    )

                    quick_label = f"{row['티커']} | {row['기업명']}"
                    if st.button("메인 페이지에서 보기", key=f"{section_key}_{mode}_{row['티커']}", use_container_width=True):
                        st.session_state["timing_selected_label"] = quick_label
                        st.toast(f"{row['티커']} 선택값을 저장했어요. 1번 프로젝트 메인에서 바로 이어서 볼 수 있습니다.")


# -----------------------------------
# Fear & Greed / FX
# -----------------------------------
@st.cache_data(ttl=1800)
def load_fear_and_greed():
    try:
        import fear_and_greed

        fg = fear_and_greed.get()
        value = safe_round(getattr(fg, "value", None), 1)
        label = normalize_fng_rating(getattr(fg, "description", None))
        updated_raw = getattr(fg, "last_update", None)
        updated = updated_raw.strftime("%Y-%m-%d %H:%M:%S") if updated_raw else "-"
        return {
            "value": value,
            "label": label,
            "updated": updated,
            "previous_close": None,
            "source": "package",
            "error": None,
            "package_missing": False,
        }
    except ModuleNotFoundError:
        return {
            "value": None,
            "label": "패키지 설치 필요",
            "updated": "-",
            "previous_close": None,
            "source": "none",
            "error": "pip install fear-and-greed",
            "package_missing": True,
        }
    except Exception as e:
        return {
            "value": None,
            "label": "불러오기 실패",
            "updated": "-",
            "previous_close": None,
            "source": "package",
            "error": str(e),
            "package_missing": False,
        }


@st.cache_data(ttl=1800)
def load_usdkrw():
    try:
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=10)
        url = (
            f"{FRANKFURTER_BASE}/{start_date.isoformat()}..{end_date.isoformat()}"
            "?base=USD&symbols=KRW"
        )
        req = Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json,text/plain,*/*",
            },
        )
        with urlopen(req, timeout=12) as response:
            raw = json.loads(response.read().decode("utf-8"))

        rates = raw.get("rates", {})
        points = []
        for date_str, values in rates.items():
            krw = values.get("KRW") if isinstance(values, dict) else None
            if krw is not None:
                points.append((date_str, float(krw)))

        points.sort(key=lambda x: x[0])

        if points:
            current_date, current_value = points[-1]
            prev_value = points[-2][1] if len(points) >= 2 else None
            delta = safe_round(current_value - prev_value, 2) if prev_value is not None else None
            return {
                "value": safe_round(current_value, 2),
                "delta": delta,
                "updated": current_date,
                "source": "frankfurter",
            }
    except Exception:
        pass

    for fx_ticker in FX_TICKERS:
        try:
            hist = yf.download(
                fx_ticker,
                period="10d",
                interval="1d",
                auto_adjust=False,
                progress=False,
                threads=False,
            )
            close_series = extract_close_series(hist)
            if close_series.empty:
                continue

            current = safe_round(close_series.iloc[-1], 2)
            prev = safe_round(close_series.iloc[-2], 2) if len(close_series) >= 2 else None
            delta = safe_round(current - prev, 2) if current is not None and prev is not None else None
            updated = close_series.index[-1]
            updated_text = updated.strftime("%Y-%m-%d") if hasattr(updated, "strftime") else str(updated)

            return {
                "value": current,
                "delta": delta,
                "updated": updated_text,
                "source": f"yfinance:{fx_ticker}",
            }
        except Exception:
            continue

    return {"value": None, "delta": None, "updated": "-", "source": "none"}


# -----------------------------------
# 데이터 로드
# -----------------------------------
@st.cache_data(ttl=1800)
def load_market_data(watchlist):
    ticker_list = [ticker for _, ticker in watchlist]
    name_map = {ticker: name for name, ticker in watchlist}
    base_rank_map = {ticker: idx + 1 for idx, (_, ticker) in enumerate(watchlist)}

    hist_1y = yf.download(
        tickers=ticker_list,
        period="1y",
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=True,
    )

    hist_covid = yf.download(
        tickers=ticker_list,
        start=COVID_START,
        end=COVID_END,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=True,
    )

    hist_gfc = yf.download(
        tickers=ticker_list,
        start=GFC_START,
        end=GFC_END,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=True,
    )

    rows = []

    for ticker in ticker_list:
        company_name = name_map[ticker]

        try:
            close_1y = get_hist_series(hist_1y, "Close", ticker).dropna()
            high_1y = get_hist_series(hist_1y, "High", ticker).dropna()

            current_price = safe_round(close_1y.iloc[-1]) if not close_1y.empty else None
            fifty_two_week_high = safe_round(high_1y.max()) if not high_1y.empty else None
            current_drop_pct = calc_drop_pct(current_price, fifty_two_week_high)

            pandemic_drop = calc_crisis_drop(hist_covid, ticker)
            pandemic_gap = calc_gap(current_drop_pct, pandemic_drop)
            pandemic_reach = calc_progress(current_drop_pct, pandemic_drop)

            gfc_drop = calc_crisis_drop(hist_gfc, ticker)
            gfc_gap = calc_gap(current_drop_pct, gfc_drop)
            gfc_reach = calc_progress(current_drop_pct, gfc_drop)

            market_cap_b = get_market_cap_billion(ticker)

            rows.append(
                {
                    "기업명": company_name,
                    "티커": ticker,
                    "기본순서": base_rank_map[ticker],
                    "정렬용 시가총액($B)": market_cap_b,
                    "현재가": current_price,
                    "52주 최고가": fifty_two_week_high,
                    "현재 하락률(%)": current_drop_pct,
                    "하락 상태": drop_band(current_drop_pct),
                    "팬데믹 하락 기준(%)": pandemic_drop,
                    "팬데믹 달성률(%)": pandemic_reach,
                    "팬데믹까지 남은 폭(%p)": pandemic_gap,
                    "팬데믹 근접도": proximity_label(pandemic_gap),
                    "금융위기 하락 기준(%)": gfc_drop,
                    "금융위기 달성률(%)": gfc_reach,
                    "금융위기까지 남은 폭(%p)": gfc_gap,
                    "금융위기 근접도": proximity_label(gfc_gap),
                    "30% 하락 가격": safe_round(fifty_two_week_high * 0.70) if fifty_two_week_high else None,
                    "35% 하락 가격": safe_round(fifty_two_week_high * 0.65) if fifty_two_week_high else None,
                    "40% 하락 가격": safe_round(fifty_two_week_high * 0.60) if fifty_two_week_high else None,
                    "45% 하락 가격": safe_round(fifty_two_week_high * 0.55) if fifty_two_week_high else None,
                    "50% 하락 가격": safe_round(fifty_two_week_high * 0.50) if fifty_two_week_high else None,
                }
            )
        except Exception as e:
            rows.append(
                {
                    "기업명": company_name,
                    "티커": ticker,
                    "기본순서": base_rank_map[ticker],
                    "정렬용 시가총액($B)": None,
                    "현재가": None,
                    "52주 최고가": None,
                    "현재 하락률(%)": None,
                    "하락 상태": "에러",
                    "팬데믹 하락 기준(%)": None,
                    "팬데믹 달성률(%)": None,
                    "팬데믹까지 남은 폭(%p)": None,
                    "팬데믹 근접도": "에러",
                    "금융위기 하락 기준(%)": None,
                    "금융위기 달성률(%)": None,
                    "금융위기까지 남은 폭(%p)": None,
                    "금융위기 근접도": "에러",
                    "30% 하락 가격": None,
                    "35% 하락 가격": None,
                    "40% 하락 가격": None,
                    "45% 하락 가격": None,
                    "50% 하락 가격": None,
                    "에러": str(e),
                }
            )

    return pd.DataFrame(rows)


@st.cache_data(ttl=3600)
def load_dividend_data(dividend_list):
    yf_tickers = [item["yf_ticker"] for item in dividend_list]
    display_map = {item["yf_ticker"]: item["ticker"] for item in dividend_list}
    meta_map = {item["ticker"]: item for item in dividend_list}

    daily_hist = yf.download(
        tickers=yf_tickers,
        period="10d",
        interval="1d",
        auto_adjust=False,
        progress=False,
        actions=False,
        threads=True,
    )

    monthly_hist = yf.download(
        tickers=yf_tickers,
        period="6y",
        interval="1mo",
        auto_adjust=False,
        progress=False,
        actions=True,
        threads=True,
    )

    rows = []
    yield_history_map = {}
    yearly_table_map = {}

    for item in dividend_list:
        yf_ticker = item["yf_ticker"]
        ticker = item["ticker"]

        try:
            close_daily = get_hist_series(daily_hist, "Close", yf_ticker).dropna()
            close_monthly = get_hist_series(monthly_hist, "Close", yf_ticker).dropna()
            dividends_monthly = get_hist_series(monthly_hist, "Dividends", yf_ticker).fillna(0).sort_index()

            current_price = safe_round(close_daily.iloc[-1], 2) if not close_daily.empty else None
            annual_dividend = safe_round(calc_ttm_dividend(dividends_monthly, as_of_date=close_daily.index[-1] if not close_daily.empty else None), 4)
            current_yield = None
            if current_price not in (None, 0) and annual_dividend not in (None, 0):
                current_yield = safe_round(annual_dividend / current_price * 100, 2)

            ttm_yield_series = build_ttm_yield_series(close_monthly, dividends_monthly, years=5)
            avg_5y_yield = safe_round(ttm_yield_series.mean(), 2) if not ttm_yield_series.empty else None
            yield_gap = safe_round(current_yield - avg_5y_yield, 2) if current_yield is not None and avg_5y_yield is not None else None
            payout_frequency = infer_payout_frequency(dividends_monthly)

            last_divs = dividends_monthly[dividends_monthly > 0]
            last_dividend_date = last_divs.index.max().strftime("%Y-%m-%d") if not last_divs.empty else "-"

            rows.append(
                {
                    "기업명": item["name"],
                    "티커": ticker,
                    "야후티커": yf_ticker,
                    "섹터": item["sector"],
                    "연속 배당성장 연수": item["years"],
                    "현재가": current_price,
                    "연간 배당금(TTM,$)": annual_dividend,
                    "현재 배당률(%)": current_yield,
                    "5년 평균 배당률(%)": avg_5y_yield,
                    "배당률 갭(%p)": yield_gap,
                    "배당 주기": payout_frequency,
                    "최근 배당월": last_dividend_date,
                }
            )

            yield_history_map[ticker] = pd.DataFrame(
                {
                    "TTM 배당률(%)": ttm_yield_series,
                }
            )
            yearly_table_map[ticker] = build_yearly_dividend_table(close_monthly, dividends_monthly, years=5)
        except Exception:
            rows.append(
                {
                    "기업명": item["name"],
                    "티커": ticker,
                    "야후티커": yf_ticker,
                    "섹터": item["sector"],
                    "연속 배당성장 연수": item["years"],
                    "현재가": None,
                    "연간 배당금(TTM,$)": None,
                    "현재 배당률(%)": None,
                    "5년 평균 배당률(%)": None,
                    "배당률 갭(%p)": None,
                    "배당 주기": "-",
                    "최근 배당월": "-",
                }
            )
            yield_history_map[ticker] = pd.DataFrame(columns=["TTM 배당률(%)"])
            yearly_table_map[ticker] = pd.DataFrame(columns=["연도", "연간 배당금($)", "연말 종가($)", "연말 기준 배당률(%)"])

    df = pd.DataFrame(rows)
    df.insert(0, "순위", range(1, len(df) + 1))
    return df, yield_history_map, yearly_table_map, meta_map, display_map


# -----------------------------------
# 1번 프로젝트 화면
# -----------------------------------
def render_timing_page():
    st.title("매수 타이밍 도우미")
    st.caption("팬데믹/금융위기 기준은 각 기간 안에서 시계열 기준 최대 낙폭(max drawdown)으로 계산했습니다.")
    st.caption("외부 링크는 목표가/Forecast 페이지로 바로 가는 링크만 남겼습니다.")
    st.info("카드형으로 빠르게 훑어보고 싶으면 사이드바의 **1-1 프로젝트 | 카드형 요약** 페이지를 열어보면 됩니다.")

    with st.sidebar:
        st.header("1번 프로젝트 설정")
        top_n = st.selectbox("표시 개수", [30, 50], index=0, key="timing_top_n")
        show_only_near = st.checkbox("팬데믹 근접 종목만 보기", value=False, key="timing_show_only_near")
        sort_key = st.selectbox(
            "정렬 기준",
            [
                "시가총액 순(숨김 정렬)",
                "팬데믹까지 남은 폭(가까운 순)",
                "2008 금융위기까지 남은 폭(가까운 순)",
                "현재 하락률(큰 순)",
                "기업명 가나다순",
                "현재가(낮은 순)",
            ],
            index=0,
            key="timing_sort_key",
        )
        st.divider()
        if st.button("전체 캐시 새로고침", key="timing_clear_cache"):
            st.cache_data.clear()
            st.rerun()

    fg = load_fear_and_greed()
    fx = load_usdkrw()
    df = load_market_data(WATCHLIST)

    if df.empty:
        st.error("데이터를 불러오지 못했습니다.")
        st.stop()

    work_df = df.copy()

    if show_only_near:
        work_df = work_df[work_df["팬데믹 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"])]

    work_df = sort_work_df(work_df, sort_key)
    work_df = work_df.head(top_n).reset_index(drop=True)
    work_df.insert(0, "순위", range(1, len(work_df) + 1))

    avg_drop = safe_round(work_df["현재 하락률(%)"].dropna().mean(), 1)
    near_count = int(work_df["팬데믹 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"]).sum())
    gfc_data_count = int(work_df["금융위기 하락 기준(%)"].notna().sum())

    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        fg_value_text = f"{fg['value']:.1f}" if fg["value"] is not None else "-"
        st.metric("Fear & Greed", fg_value_text)
        st.caption(fg["label"])

    with c2:
        fx_value_text = f"₩{fx['value']:,.2f}" if fx["value"] is not None else "-"
        fx_delta = f"{fx['delta']:+.2f}" if fx["delta"] is not None else None
        st.metric("원/달러 환율", fx_value_text, fx_delta)
        st.caption("USD/KRW")

    with c3:
        st.metric("조회 종목 수", len(work_df))

    with c4:
        st.metric("평균 하락률", f"{avg_drop}%" if avg_drop is not None else "-")

    with c5:
        st.metric("팬데믹 근접 종목 수", near_count)

    with c6:
        st.metric("2008 데이터 보유 종목 수", gfc_data_count)

    st.caption(f"Fear & Greed 업데이트: {fg['updated']}")
    st.caption(f"환율 업데이트: {fx['updated']}")
    st.caption(f"마지막 새로고침: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    if fg.get("package_missing"):
        st.info("Fear & Greed를 표시하려면 이 앱이 실행되는 환경에 fear-and-greed 패키지를 설치해야 합니다.\n\n설치 명령: pip install fear-and-greed")

    if fg.get("error") and not fg.get("package_missing"):
        st.caption(f"Fear & Greed 로드 오류: {fg['error']}")

    if work_df.empty:
        st.warning("조건에 맞는 종목이 없습니다.")
        st.stop()

    ticker_options = [f"{row['티커']} | {row['기업명']}" for _, row in work_df.iterrows()]
    if "timing_selected_label" not in st.session_state or st.session_state["timing_selected_label"] not in ticker_options:
        st.session_state["timing_selected_label"] = ticker_options[0]
    selected_label = st.selectbox("종목 선택", ticker_options, key="timing_selected_label")
    selected_ticker = selected_label.split(" | ")[0]
    selected = work_df[work_df["티커"] == selected_ticker].iloc[0]
    selected_links = build_external_links(selected_ticker)

    tab1, tab2, tab3 = st.tabs(["📊 팬데믹 기준", "🏦 2008 금융위기", "🎯 목표가 링크"])

    with tab1:
        st.subheader("종목 테이블")

        table_columns = [
            "순위",
            "기업명",
            "티커",
            "현재가",
            "52주 최고가",
            "현재 하락률(%)",
            "하락 상태",
            "팬데믹 하락 기준(%)",
            "팬데믹 달성률(%)",
            "팬데믹까지 남은 폭(%p)",
            "팬데믹 근접도",
            "30% 하락 가격",
            "35% 하락 가격",
            "40% 하락 가격",
            "45% 하락 가격",
            "50% 하락 가격",
        ]

        st.dataframe(
            work_df[table_columns],
            use_container_width=True,
            hide_index=True,
            column_config={
                "순위": st.column_config.NumberColumn("순위", format="%d"),
                "현재가": st.column_config.NumberColumn("현재가", format="$%.2f"),
                "52주 최고가": st.column_config.NumberColumn("52주 최고가", format="$%.2f"),
                "현재 하락률(%)": st.column_config.ProgressColumn(
                    "현재 하락률",
                    help="52주 최고가 대비 현재 하락률",
                    min_value=0,
                    max_value=80,
                    format="%.1f%%",
                ),
                "팬데믹 하락 기준(%)": st.column_config.NumberColumn("팬데믹 기준", format="%.1f%%"),
                "팬데믹 달성률(%)": st.column_config.ProgressColumn(
                    "팬데믹 달성률",
                    help="현재 하락률이 팬데믹 하락폭의 몇 % 수준까지 왔는지",
                    min_value=0,
                    max_value=100,
                    format="%.1f%%",
                ),
                "팬데믹까지 남은 폭(%p)": st.column_config.NumberColumn("팬데믹까지 남은 폭", format="%.1f"),
                "30% 하락 가격": st.column_config.NumberColumn("30%", format="$%.2f"),
                "35% 하락 가격": st.column_config.NumberColumn("35%", format="$%.2f"),
                "40% 하락 가격": st.column_config.NumberColumn("40%", format="$%.2f"),
                "45% 하락 가격": st.column_config.NumberColumn("45%", format="$%.2f"),
                "50% 하락 가격": st.column_config.NumberColumn("50%", format="$%.2f"),
            },
        )

        st.divider()
        left, right = st.columns([1, 1])

        with left:
            st.subheader(f"{selected['기업명']} 상세")
            st.write(f"**순위:** {selected['순위']}")
            st.write(f"**티커:** {selected['티커']}")
            st.write(f"**현재가:** {fmt_money(selected['현재가'])}")
            st.write(f"**52주 최고가:** {fmt_money(selected['52주 최고가'])}")
            st.write(f"**현재 하락률:** {fmt_pct(selected['현재 하락률(%)'])}")
            st.write(f"**하락 상태:** {selected['하락 상태']}")
            st.write(f"**팬데믹 하락 기준:** {fmt_pct(selected['팬데믹 하락 기준(%)'])}")
            st.write(f"**팬데믹 달성률:** {fmt_pct(selected['팬데믹 달성률(%)'])}")
            st.write(f"**팬데믹까지 남은 폭:** {fmt_pct_point(selected['팬데믹까지 남은 폭(%p)'])}")
            st.write(f"**팬데믹 근접도:** {selected['팬데믹 근접도']}")

            st.markdown("**목표가 바로가기**")
            st.markdown(f"- [TipRanks Forecast]({selected_links['TipRanks']})")
            st.markdown(f"- [Stock Analysis Forecast]({selected_links['Stock Analysis Forecast']})")

        with right:
            st.subheader("가격 구간")
            price_df = pd.DataFrame(
                {
                    "구간": ["30%", "35%", "40%", "45%", "50%"],
                    "가격": [
                        fmt_money(selected["30% 하락 가격"]),
                        fmt_money(selected["35% 하락 가격"]),
                        fmt_money(selected["40% 하락 가격"]),
                        fmt_money(selected["45% 하락 가격"]),
                        fmt_money(selected["50% 하락 가격"]),
                    ],
                }
            )
            st.dataframe(price_df, use_container_width=True, hide_index=True)

    with tab2:
        st.subheader("2008 금융위기 기준 테이블")
        st.caption("2008 이전에 상장되지 않은 종목은 데이터가 비어 있을 수 있음")

        gfc_columns = [
            "순위",
            "기업명",
            "티커",
            "현재가",
            "현재 하락률(%)",
            "금융위기 하락 기준(%)",
            "금융위기 달성률(%)",
            "금융위기까지 남은 폭(%p)",
            "금융위기 근접도",
        ]

        st.dataframe(
            work_df[gfc_columns],
            use_container_width=True,
            hide_index=True,
            column_config={
                "순위": st.column_config.NumberColumn("순위", format="%d"),
                "현재가": st.column_config.NumberColumn("현재가", format="$%.2f"),
                "현재 하락률(%)": st.column_config.ProgressColumn(
                    "현재 하락률",
                    min_value=0,
                    max_value=80,
                    format="%.1f%%",
                ),
                "금융위기 하락 기준(%)": st.column_config.NumberColumn("2008 기준", format="%.1f%%"),
                "금융위기 달성률(%)": st.column_config.ProgressColumn(
                    "2008 달성률",
                    help="현재 하락률이 금융위기 하락폭의 몇 % 수준까지 왔는지",
                    min_value=0,
                    max_value=100,
                    format="%.1f%%",
                ),
                "금융위기까지 남은 폭(%p)": st.column_config.NumberColumn("2008까지 남은 폭", format="%.1f"),
            },
        )

        st.divider()
        left, right = st.columns([1, 1])

        with left:
            st.subheader(f"{selected['기업명']} | 2008 금융위기 비교")
            st.write(f"**현재 하락률:** {fmt_pct(selected['현재 하락률(%)'])}")
            st.write(f"**2008 금융위기 하락 기준:** {fmt_pct(selected['금융위기 하락 기준(%)'])}")
            st.write(f"**2008 금융위기 달성률:** {fmt_pct(selected['금융위기 달성률(%)'])}")
            st.write(f"**2008 금융위기까지 남은 폭:** {fmt_pct_point(selected['금융위기까지 남은 폭(%p)'])}")
            st.write(f"**2008 금융위기 근접도:** {selected['금융위기 근접도']}")

        with right:
            compare_df = pd.DataFrame(
                {
                    "구분": ["현재 하락률", "팬데믹 기준", "2008 금융위기 기준"],
                    "값": [
                        fmt_pct(selected['현재 하락률(%)']),
                        fmt_pct(selected['팬데믹 하락 기준(%)']),
                        fmt_pct(selected['금융위기 하락 기준(%)']),
                    ],
                }
            )
            st.dataframe(compare_df, use_container_width=True, hide_index=True)

    with tab3:
        st.subheader(f"{selected['기업명']} 목표가 링크")
        c1, c2 = st.columns(2)

        with c1:
            st.markdown(f"[TipRanks Forecast]({selected_links['TipRanks']})")
        with c2:
            st.markdown(f"[Stock Analysis Forecast]({selected_links['Stock Analysis Forecast']})")

        st.divider()
        st.subheader("전체 종목 목표가 링크")

        links_rows = []
        for _, row in work_df.iterrows():
            links = build_external_links(row["티커"])
            links_rows.append(
                {
                    "기업명": row["기업명"],
                    "티커": row["티커"],
                    "TipRanks": links["TipRanks"],
                    "Stock Analysis Forecast": links["Stock Analysis Forecast"],
                }
            )

        links_df = pd.DataFrame(links_rows)

        st.dataframe(
            links_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "TipRanks": st.column_config.LinkColumn("TipRanks", display_text="열기"),
                "Stock Analysis Forecast": st.column_config.LinkColumn("Stock Analysis Forecast", display_text="열기"),
            },
        )


# -----------------------------------
# 1-1 프로젝트 화면
# -----------------------------------
def render_timing_cards_page():
    st.title("매수 카드형 요약")
    st.caption("1번 프로젝트를 카드형으로 빠르게 훑어보는 서브 페이지입니다. 맨 위를 크게 차지하지 않도록 따로 뺐습니다.")
    st.caption("카드에서 종목을 찍어두면 1번 메인 페이지의 종목 선택값으로 이어집니다.")

    with st.sidebar:
        st.header("1-1 카드 페이지 설정")
        card_count = st.selectbox("섹션당 카드 수", [3, 6, 9], index=1, key="timing_card_count")
        show_gfc_cards = st.checkbox("2008 금융위기 카드 보기", value=True, key="timing_show_gfc_cards")
        st.caption("메인 표 대신 카드로 후보를 먼저 거르는 용도에 맞췄습니다.")
        st.divider()
        if st.button("카드 페이지 캐시 새로고침", key="timing_card_clear_cache"):
            st.cache_data.clear()
            st.rerun()

    df = load_market_data(WATCHLIST)

    if df.empty:
        st.error("데이터를 불러오지 못했습니다.")
        st.stop()

    near_count = int(df["팬데믹 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"]).sum())
    gfc_count = int(df["금융위기 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"]).sum())
    avg_drop = safe_round(df["현재 하락률(%)"].dropna().mean(), 1)
    max_drop = safe_round(df["현재 하락률(%)"].dropna().max(), 1)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("전체 종목 수", len(df))
    with c2:
        st.metric("팬데믹 근접 종목", near_count)
    with c3:
        st.metric("평균 하락률", f"{avg_drop}%" if avg_drop is not None else "-")
    with c4:
        st.metric("최대 하락률", f"{max_drop}%" if max_drop is not None else "-")

    tabs = ["📉 팬데믹 근접", "🔻 현재 낙폭 상위"]
    if show_gfc_cards:
        tabs.append("🏦 2008 금융위기 근접")

    tab_objects = st.tabs(tabs)
    with tab_objects[0]:
        render_timing_cards_grid(df, mode="pandemic", top_n=card_count, section_key="timing_cards")

    with tab_objects[1]:
        render_timing_cards_grid(df, mode="drop", top_n=card_count, section_key="timing_cards")

    if show_gfc_cards:
        with tab_objects[2]:
            st.caption(f"2008 기준 비교 가능한 종목 중 근접도가 높은 {gfc_count}개를 먼저 살펴보면 됩니다.")
            render_timing_cards_grid(df, mode="gfc", top_n=card_count, section_key="timing_cards")


# -----------------------------------
# 2번 프로젝트 화면
# -----------------------------------
def render_dividend_page():
    st.title("배당률 관점 페이지")
    st.caption("배당귀족주(Dividend Aristocrats) 중심으로 현재 배당률, 5년 평균 배당률, 세후 실수령 배당금 계산을 같이 보도록 만들었습니다.")
    st.caption("5년 평균 배당률은 yfinance 배당 이벤트와 월말 종가를 이용해 서버에서 직접 계산한 TTM 배당률 평균입니다.")

    with st.sidebar:
        st.header("2번 프로젝트 설정")
        min_years = st.slider("최소 연속 배당성장 연수", 25, 65, 25, 1, key="div_min_years")
        selected_sectors = st.multiselect(
            "섹터 필터",
            sorted({item["sector"] for item in DIVIDEND_ARISTOCRATS}),
            default=[],
            key="div_selected_sectors",
        )
        sort_key = st.selectbox(
            "정렬 기준",
            [
                "배당 매력도 높은 순",
                "현재 배당률 높은 순",
                "5년 평균 대비 상단 갭 큰 순",
                "연속 배당성장 연수 높은 순",
                "연간 배당금 높은 순",
                "현재가 낮은 순",
                "기업명 가나다순",
            ],
            index=0,
            key="div_sort_key",
        )
        st.caption("복잡한 필터는 줄이고, 배당 매력도 중심으로 빠르게 보게 했습니다.")
        st.divider()
        if st.button("배당 페이지 캐시 새로고침", key="div_clear_cache"):
            st.cache_data.clear()
            st.rerun()

    fx = load_usdkrw()
    div_df, yield_history_map, yearly_table_map, meta_map, _ = load_dividend_data(DIVIDEND_ARISTOCRATS)

    scored_df = enrich_dividend_scores(div_df)
    work_df = scored_df.copy()
    work_df = work_df[work_df["연속 배당성장 연수"] >= min_years]
    if selected_sectors:
        work_df = work_df[work_df["섹터"].isin(selected_sectors)]

    work_df = sort_dividend_df(work_df, sort_key).reset_index(drop=True)
    work_df.insert(0, "보기순서", range(1, len(work_df) + 1))

    if work_df.empty:
        st.warning("현재 필터 조건에 맞는 종목이 없습니다.")
        st.stop()

    avg_current_yield = safe_round(work_df["현재 배당률(%)"].dropna().mean(), 2)
    avg_5y_yield = safe_round(work_df["5년 평균 배당률(%)"].dropna().mean(), 2)
    above_avg_count = int((work_df["배당률 갭(%p)"].fillna(-999) > 0).sum())
    avg_score = safe_round(work_df["배당 매력 점수"].dropna().mean(), 0)
    valid_count = int(work_df["현재 배당률(%)"].notna().sum())

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.metric("조회 종목 수", len(work_df))
    with c2:
        st.metric("평균 현재 배당률", fmt_pct(avg_current_yield))
    with c3:
        st.metric("5년 평균 상회 종목 수", above_avg_count)
    with c4:
        st.metric("평균 배당 매력 점수", f"{int(avg_score)}/100" if avg_score is not None else "-")
    with c5:
        fx_value_text = f"₩{fx['value']:,.2f}" if fx["value"] is not None else "-"
        fx_delta = f"{fx['delta']:+.2f}" if fx["delta"] is not None else None
        st.metric("원/달러 환율", fx_value_text, fx_delta)

    st.caption(f"환율 업데이트: {fx['updated']}")
    st.caption(f"배당 데이터 계산 기준 시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    st.caption(f"유효 배당 데이터 보유 종목 수: {valid_count} · 평균 5년 배당률: {fmt_pct(avg_5y_yield)}")

    render_dividend_cards(work_df)
    st.divider()

    table_columns = [
        "보기순서",
        "기업명",
        "티커",
        "섹터",
        "연속 배당성장 연수",
        "현재가",
        "연간 배당금(TTM,$)",
        "현재 배당률(%)",
        "5년 평균 배당률(%)",
        "배당률 갭(%p)",
        "배당 매력 점수",
        "배당 판단",
        "배당 주기",
        "최근 배당월",
    ]

    st.subheader("배당귀족주 테이블")
    st.dataframe(
        work_df[table_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "보기순서": st.column_config.NumberColumn("순위", format="%d"),
            "현재가": st.column_config.NumberColumn("현재가", format="$%.2f"),
            "연간 배당금(TTM,$)": st.column_config.NumberColumn("연간 배당금(TTM)", format="$%.4f"),
            "현재 배당률(%)": st.column_config.ProgressColumn(
                "현재 배당률",
                min_value=0,
                max_value=10,
                format="%.2f%%",
            ),
            "5년 평균 배당률(%)": st.column_config.NumberColumn("5년 평균 배당률", format="%.2f%%"),
            "배당률 갭(%p)": st.column_config.NumberColumn("현재-5년평균", format="%.2f"),
            "배당 매력 점수": st.column_config.ProgressColumn(
                "배당 매력 점수",
                min_value=0,
                max_value=100,
                format="%d점",
            ),
        },
    )

    ticker_options = [f"{row['티커']} | {row['기업명']}" for _, row in work_df.iterrows()]
    if "div_selected_label" not in st.session_state or st.session_state["div_selected_label"] not in ticker_options:
        st.session_state["div_selected_label"] = ticker_options[0]

    selected_label = st.selectbox("배당 상세 종목 선택", ticker_options, key="div_selected_label")
    selected_ticker = selected_label.split(" | ")[0]
    selected = work_df[work_df["티커"] == selected_ticker].iloc[0]
    selected_meta = meta_map[selected_ticker]
    selected_links = build_dividend_links(selected_ticker, selected_meta["yf_ticker"], selected_meta["name"])

    tab1, tab2, tab3 = st.tabs(["📈 배당률 비교", "🧮 실수령 배당금 계산기", "🔗 검증용 링크"])

    with tab1:
        summary_col, viz_col = st.columns([1.0, 1.0])
        with summary_col:
            st.subheader(f"{selected['기업명']} 요약")
            st.write(f"**티커:** {selected['티커']}")
            st.write(f"**섹터:** {selected['섹터']}")
            st.write(f"**연속 배당성장 연수:** {int(selected['연속 배당성장 연수'])}년")
            st.write(f"**현재가:** {fmt_money(selected['현재가'])}")
            st.write(f"**연간 배당금(TTM):** {fmt_money(selected['연간 배당금(TTM,$)'])}")
            st.write(f"**현재 배당률:** {fmt_pct(selected['현재 배당률(%)'])}")
            st.write(f"**5년 평균 배당률:** {fmt_pct(selected['5년 평균 배당률(%)'])}")
            st.write(f"**배당률 갭:** {fmt_pct_point(selected['배당률 갭(%p)'])}")
            st.write(f"**배당 매력 점수:** {int(selected['배당 매력 점수']) if not pd.isna(selected['배당 매력 점수']) else '-'} / 100")
            st.write(f"**배당 판단:** {selected['배당 판단']}")
            st.write(f"**배당 주기:** {selected['배당 주기']}")
            st.write(f"**최근 배당월:** {selected['최근 배당월']}")

            gap_value = selected["배당률 갭(%p)"]
            if gap_value is not None and not pd.isna(gap_value):
                if gap_value >= 1.5:
                    st.success("현재 배당률이 5년 평균보다 꽤 높습니다. 배당률 기준으로는 가격이 상대적으로 눌려 있을 가능성이 있습니다.")
                elif gap_value > 0:
                    st.success("현재 배당률이 5년 평균보다 높습니다. 배당률 관점에서는 평균 대비 약간 매력적인 구간일 수 있습니다.")
                elif gap_value > -0.5:
                    st.info("현재 배당률이 5년 평균 근처입니다. 배당률만 보면 무난한 중립 구간에 가깝습니다.")
                else:
                    st.info("현재 배당률이 5년 평균보다 낮습니다. 가격이 오른 상태이거나 최근 배당 증가폭이 아직 가격 상승을 따라가지 못한 상태일 수 있습니다.")

        with viz_col:
            st.subheader("현재 vs 5년 평균 시각화")
            st.markdown(
                build_gap_gauge_html(selected["현재 배당률(%)"], selected["5년 평균 배당률(%)"]),
                unsafe_allow_html=True,
            )
            compare_df = pd.DataFrame(
                {
                    "배당률(%)": [selected["현재 배당률(%)"], selected["5년 평균 배당률(%)"]],
                },
                index=["현재", "5년 평균"],
            )
            st.bar_chart(compare_df, use_container_width=True)

        st.divider()
        st.subheader("최근 5개년 연말 기준 배당 요약")
        yearly_df = yearly_table_map.get(selected_ticker, pd.DataFrame())
        st.dataframe(
            yearly_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "연간 배당금($)": st.column_config.NumberColumn("연간 배당금", format="$%.4f"),
                "연말 종가($)": st.column_config.NumberColumn("연말 종가", format="$%.2f"),
                "연말 기준 배당률(%)": st.column_config.NumberColumn("연말 기준 배당률", format="%.2f%%"),
            },
        )

        st.divider()
        st.subheader("TTM 배당률 5년 추이")
        chart_df = yield_history_map.get(selected_ticker, pd.DataFrame()).copy()
        if chart_df.empty:
            st.info("차트 데이터가 부족합니다.")
        else:
            st.line_chart(chart_df, use_container_width=True)

    with tab2:
        st.subheader("1주 / N주 배당금 계산기")
        calc_col1, calc_col2, calc_col3, calc_col4 = st.columns(4)
        with calc_col1:
            shares = st.number_input("보유 주식 수", min_value=1.0, value=1.0, step=1.0, key="div_calc_shares")
        with calc_col2:
            purchase_price = st.number_input(
                "매수가($, 1주당)",
                min_value=0.01,
                value=float(selected["현재가"]) if selected["현재가"] is not None else 100.0,
                step=0.5,
                key="div_calc_purchase_price",
            )
        with calc_col3:
            current_fx = fx["value"] if fx["value"] is not None else 1400.0
            fx_override = st.number_input("적용 환율(원/$)", min_value=500.0, value=float(current_fx), step=1.0, key="div_calc_fx")
        with calc_col4:
            tax_toggle = st.toggle("배당소득세 반영", value=True, key="div_tax_toggle")
            tax_rate = st.number_input("세율(%)", min_value=0.0, max_value=50.0, value=float(DEFAULT_DIVIDEND_TAX), step=0.1, key="div_tax_rate")

        annual_div_per_share = selected["연간 배당금(TTM,$)"] or 0.0
        gross_dividend_usd = annual_div_per_share * shares
        net_dividend_usd = gross_dividend_usd * (1 - tax_rate / 100)
        shown_dividend_usd = net_dividend_usd if tax_toggle else gross_dividend_usd
        shown_dividend_krw = shown_dividend_usd * fx_override

        invested_usd = purchase_price * shares
        invested_krw = invested_usd * fx_override
        gross_yoc = (gross_dividend_usd / invested_usd * 100) if invested_usd else None
        net_yoc = (net_dividend_usd / invested_usd * 100) if invested_usd else None

        s1, s2, s3, s4 = st.columns(4)
        with s1:
            st.metric("총 투자금($)", fmt_money(invested_usd))
        with s2:
            st.metric("총 투자금(원)", fmt_won(invested_krw))
        with s3:
            st.metric("연간 배당금($)", fmt_money(shown_dividend_usd))
        with s4:
            st.metric("연간 배당금(원)", fmt_won(shown_dividend_krw))

        info_left, info_right = st.columns(2)
        with info_left:
            st.write(f"**세전 연간 배당금:** {fmt_money(gross_dividend_usd)}")
            st.write(f"**세후 연간 배당금({tax_rate:.1f}% 반영):** {fmt_money(net_dividend_usd)}")
            st.write(f"**현재가 기준 배당률:** {fmt_pct(selected['현재 배당률(%)'])}")
        with info_right:
            st.write(f"**세전 Yield on Cost:** {fmt_pct(gross_yoc)}")
            st.write(f"**세후 Yield on Cost:** {fmt_pct(net_yoc)}")
            st.write(f"**계산 기준 환율:** ₩{fx_override:,.2f}")

        st.caption("예: 스타벅스를 1주 100달러에 샀다고 가정하면, 위 계산기에서 매수가를 100으로 바꾸고 1주 기준 세전/세후 배당금을 바로 볼 수 있습니다.")

    with tab3:
        st.subheader(f"{selected['기업명']} 검증용 링크")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(f"[Stock Analysis 배당 페이지]({selected_links['Stock Analysis']})")
        with c2:
            st.markdown(f"[Macrotrends Dividend Yield History]({selected_links['Macrotrends']})")
        with c3:
            st.markdown(f"[Yahoo Finance]({selected_links['Yahoo Finance']})")

        st.divider()
        st.subheader("이 페이지 로직")
        st.markdown(
            "- 현재 배당률: 최근 12개월 배당금(TTM) ÷ 현재가\n"
            "- 5년 평균 배당률: 지난 5년 월말 기준 TTM 배당률 평균\n"
            "- 배당 매력 점수: 현재-5년 평균 갭 + 현재 배당률 + 연속 배당성장 연수를 종합\n"
            "- 실수령 배당금: 연간 배당금 × (1 - 세율)\n"
            "- 원화 환산: 달러 금액 × 적용 환율"
        )


# -----------------------------------
# 메인 라우팅
# -----------------------------------
if hasattr(st, "Page") and hasattr(st, "navigation"):
    navigation = st.navigation(
        [
            st.Page(render_timing_page, title="1번 프로젝트 | 매수 타이밍", icon="📉", default=False),
            st.Page(render_timing_cards_page, title="1-1 프로젝트 | 카드형 요약", icon="🗂️", default=False),
            st.Page(render_dividend_page, title="2번 프로젝트 | 배당률 관점", icon="💵", default=True),
        ],
        position="sidebar",
    )
    navigation.run()
else:
    with st.sidebar:
        st.header("페이지")
        page = st.radio(
            "이동",
            ["1번 프로젝트 | 매수 타이밍", "1-1 프로젝트 | 카드형 요약", "2번 프로젝트 | 배당률 관점"],
            index=2,
        )
        if st.button("전체 캐시 새로고침"):
            st.cache_data.clear()
            st.rerun()

    if page.startswith("1-1"):
        render_timing_cards_page()
    elif page.startswith("1번"):
        render_timing_page()
    else:
        render_dividend_page()
