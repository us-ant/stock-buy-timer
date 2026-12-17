import json
import re
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="투자 도우미 · V5.12",
    layout="wide",
    initial_sidebar_state="auto",
)

# -----------------------------------
# 1번 프로젝트: 매수 타이밍 도우미
# -----------------------------------
# S&P 500 기업 시가총액 순위.

from pathlib import Path
from tempfile import NamedTemporaryFile
import os

SNAPSHOT_PATH = Path.home() / ".stock_buy_timer" / "spy_top50_v1.json"
KOREAN_NAMES = {'AAPL': '애플',
 'ABBV': '애브비',
 'ABNB': '에어비앤비',
 'ABT': '애보트',
 'ADBE': '어도비',
 'ADI': '아날로그 디바이시스',
 'AMAT': '어플라이드 머티리얼즈',
 'AMD': 'AMD',
 'AMGN': '암젠',
 'AMZN': '아마존',
 'ANET': '아리스타 네트웍스',
 'APH': '암페놀',
 'APP': '앱러빈',
 'ARM': 'ARM',
 'ASML': 'ASML',
 'AVGO': '브로드컴',
 'AXP': '아메리칸 익스프레스',
 'BAC': '뱅크오브아메리카',
 'BKNG': '부킹홀딩스',
 'BLK': '블랙록',
 'BRK-B': '버크셔 해서웨이 B',
 'C': '씨티그룹',
 'CAT': '캐터필러',
 'CEG': '컨스텔레이션 에너지',
 'CI': '시그나',
 'CMCSA': '컴캐스트',
 'CME': 'CME 그룹',
 'CMG': '치폴레',
 'COST': '코스트코',
 'CRWD': '크라우드스트라이크',
 'CSCO': '시스코',
 'CVS': 'CVS 헬스',
 'CVX': '셰브론',
 'DIS': '디즈니',
 'ELV': '엘리번스 헬스',
 'EQIX': '에퀴닉스',
 'GE': 'GE 에어로스페이스',
 'GEV': 'GE 버노바',
 'GILD': '길리어드',
 'GIS': '제너럴 밀스',
 'GOOG': '알파벳 C',
 'GOOGL': '알파벳',
 'GS': '골드만삭스',
 'HD': '홈디포',
 'HON': '허니웰',
 'HRL': '호멜 푸즈',
 'HSY': '허쉬',
 'IBM': 'IBM',
 'INTC': '인텔',
 'INTU': '인튜이트',
 'ISRG': '인튜이티브 서지컬',
 'JNJ': '존슨앤드존슨',
 'JPM': 'JP모건 체이스',
 'KDP': '큐리그 닥터페퍼',
 'KLAC': 'KLA',
 'KO': '코카콜라',
 'LIN': '린데',
 'LLY': '일라이 릴리',
 'LMT': '록히드마틴',
 'LOW': '로우스',
 'LRCX': '램리서치',
 'LULU': '룰루레몬',
 'NKE': '나이키',
 'MA': '마스터카드',
 'MCD': '맥도날드',
 'MDLZ': '몬델리즈',
 'META': '메타',
 'MRK': '머크',
 'MS': '모건스탠리',
 'DELL':'델 테크놀로지스',
 'MSFT': '마이크로소프트',
 'MU': '마이크론',
 'NEE': '넥스트에라 에너지',
 'NFLX': '넷플릭스',
 'NOC': '노스롭그루먼',
 'NVDA': '엔비디아',
 'ORCL': '오라클',
 'PANW': '팔로알토 네트웍스',
 'PDD': 'PDD',
 'PEP': '펩시코',
 'PFE': '화이자',
 'PG': 'P&G',
 'PLTR': '팔란티어',
 'PM': '필립모리스',
 'QCOM': '퀄컴',
 'RTX': 'RTX',
 'SBUX': '스타벅스',
 'SHOP': '쇼피파이',
 'SNDK': '샌디스크',
 'SNY': '사노피',
 'STX': '시게이트',
 'TEM': '템퍼스 AI',
 'TMO': '써모 피셔 사이언티픽',
 'TMUS': 'T-모바일',
 'TSLA': '테슬라',
 'TSM': 'TSMC',
 'TXN': '텍사스 인스트루먼트',
 'UNH': '유나이티드헬스',
 'V': '비자',
 'VRTX': '버텍스 파마슈티컬스',
 'VZ': '버라이즌',
 'WDC': '웨스턴 디지털',
 'WELL': '웰타워',
 'WFC': '웰스파고',
 'WMT': '월마트',
 'XOM': '엑슨모빌',
 'YUM': '얌 브랜즈'}
SEED_CODES = "AAPL MSFT NVDA GOOGL AMZN AVGO META LLY BRK-B TSLA MU JPM V AMD JNJ XOM WMT MA ABBV CSCO COST PLTR PG CVX KO PANW GE MRK HD UNH BAC PM RTX INTC AMGN IBM TMO NFLX CAT TXN CRWD AMAT GS LIN DIS WFC LRCX ORCL MCD ANET".split()


def persist_snapshot(path, snapshot):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as tmp:
        json.dump(snapshot,tmp,ensure_ascii=False)
    try:
        os.replace(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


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
    start_date = end_date - pd.DateOffset(years=1)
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

    return pd.Series(data, dtype="float64").tail(years*12)


def build_yearly_dividend_table(close_series, dividend_series, years=5):
    close_series = close_series.dropna().sort_index()
    dividend_series = dividend_series.dropna().sort_index()
    dividend_series = dividend_series[dividend_series > 0]
    if close_series.empty:
        return pd.DataFrame(columns=["연도", "연간 배당금($)", "연말 종가($)", "연말 기준 배당률(%)"])

    latest_year = min(int(close_series.index.max().year),datetime.now(timezone.utc).year-1)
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
    work.loc[work["현재 배당률(%)"].isna() | work["배당률 갭(%p)"].isna(), "배당 매력 점수"] = float("nan")
    work["배당 판단"] = work["배당률 갭(%p)"].apply(dividend_gap_label)
    return work


def period_history(series):
    """Anchor at the last quote, using calendar offsets and the prior available observation."""
    series = pd.to_numeric(series, errors="coerce").dropna().sort_index()
    if series.empty:
        return {}
    end = pd.Timestamp(series.index[-1]).normalize()
    result = {}
    for key, target in (("week", end - timedelta(days=7)),
                        ("month", end - pd.DateOffset(months=1))):
        before = series.loc[:target]
        if before.empty:
            continue
        day = pd.Timestamp(before.index[-1]).normalize()
        value = float(before.iloc[-1])
        # Avoid silently substituting a much older quote after an outage.
        if (target-day).days <= 5 and pd.notna(value):
            result[key] = (day.strftime("%Y-%m-%d"), value)
    return result


def sentiment_snapshot():
    # Reuse the same response for the current reading and CNN's comparison fields.
    import fear_and_greed
    try:
        from fear_and_greed.cnn import Fetcher
    except ImportError:
        return fear_and_greed.get(), {}
    snapshot = {}
    def collect():
        payload = Fetcher()()
        snapshot.update(payload.get("fear_and_greed", {}))
        return payload
    fg = fear_and_greed.get(fetcher=collect)
    history = {}
    for key, name in (("week","previous_1_week"), ("month","previous_1_month")):
        try:
            point = float(snapshot[name])
        except (TypeError, ValueError, KeyError):
            continue
        if 0 <= point <= 100:
            history[key] = (None, point)
    return fg, history


@st.cache_data(ttl=1800)
def load_fear_and_greed():
    try:
        fg, history = sentiment_snapshot()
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
            "history": history,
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
            "history": history,
            "error": str(e),
            "package_missing": False,
        }


@st.cache_data(ttl=1800)
def load_usdkrw():
    try:
        end_date = datetime.now(timezone.utc).date()
        start_date = end_date - timedelta(days=50)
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
                "history": period_history(pd.Series([v for d,v in points], index=pd.to_datetime([d for d,v in points]))),
            }
    except Exception:
        pass

    for fx_ticker in FX_TICKERS:
        try:
            hist = yf.download(
                fx_ticker,
                period="3mo",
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
                "history": period_history(close_series),
            }
        except Exception:
            continue

    return {"value": None, "delta": None, "updated": "-", "source": "none"}


# -----------------------------------
# 데이터 로드
# -----------------------------------
@st.cache_data(ttl=3600)
def load_dividend_data(dividend_list):
    yf_tickers = [item["yf_ticker"] for item in dividend_list]
    display_map = {item["yf_ticker"]: item["ticker"] for item in dividend_list}
    meta_map = {item["ticker"]: item for item in dividend_list}

    def download_or_empty(**kwargs):
        try:
            return yf.download(**kwargs)
        except Exception:
            return pd.DataFrame()
    daily_hist = download_or_empty(
        tickers=yf_tickers,
        period="6y",
        interval="1d",
        auto_adjust=False,
        progress=False,
        actions=True,
        threads=4,timeout=8,
    )

    rows = []
    yield_history_map = {}
    yearly_table_map = {}

    for item in dividend_list:
        yf_ticker = item["yf_ticker"]
        ticker = item["ticker"]

        try:
            close_daily = get_hist_series(daily_hist, "Close", yf_ticker).dropna()
            if close_daily.empty:
                raise ValueError("일별 종가 없음")
            close_daily=close_daily.sort_index()
            month=close_daily.index.to_period("M")
            close_monthly=close_daily.groupby(month).tail(1)
            close_monthly=close_monthly[close_monthly.index.to_period("M")<month[-1]]
            dividends_daily=get_hist_series(daily_hist, "Dividends", yf_ticker).fillna(0).sort_index()

            current_price = safe_round(close_daily.iloc[-1], 2) if not close_daily.empty else None
            annual_dividend = safe_round(calc_ttm_dividend(dividends_daily, as_of_date=close_daily.index[-1] if not close_daily.empty else None), 4)
            current_yield = None
            if current_price not in (None, 0) and annual_dividend not in (None, 0):
                current_yield = safe_round(annual_dividend / current_price * 100, 2)

            ttm_yield_series = build_ttm_yield_series(close_monthly, dividends_daily, years=5)
            avg_5y_yield = safe_round(ttm_yield_series.mean(), 2) if len(ttm_yield_series)>=57 else None
            yield_gap = safe_round(current_yield - avg_5y_yield, 2) if current_yield is not None and avg_5y_yield is not None else None
            payout_frequency = infer_payout_frequency(dividends_daily)

            last_divs = dividends_daily[dividends_daily > 0]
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
            yearly_table_map[ticker] = build_yearly_dividend_table(close_monthly, dividends_daily, years=5)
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
def dividend_detail510():
    st.page_link(DIV_PAGE,label="배당 분석 목록",icon=":material/arrow_back:")
    selected_ticker=st.query_params.get("ticker","")
    if selected_ticker not in {i["ticker"] for i in DIVIDEND_ARISTOCRATS}:
        st.info("목록에서 기업을 선택하세요.")
        return
    df,yield_history_map,yearly_table_map,meta_map,_=load_dividend_data(DIVIDEND_ARISTOCRATS)
    selected=enrich_dividend_scores(df).set_index("티커",drop=False).loc[selected_ticker]
    fx=load_usdkrw()
    heading510("DIVIDEND DETAIL",escape(KOREAN_NAMES.get(selected_ticker,selected["기업명"]))+" · "+escape(selected_ticker),"배당 내역과 실수령액을 확인하세요.")
    amount=st.session_state.get("budget510",1000)
    y=number56(selected["현재 배당률(%)"])
    if y is not None:
        st.markdown(f"**{amount:,}만원 투자 시 세전 연 {amount*y*100:,.0f}원** · 월평균 {amount*y*100/12:,.0f}원")
        st.caption("최근 12개월 배당이 유지된다고 가정한 단순 환산입니다. 실제 월별 지급액은 달라질 수 있습니다.")
    else:
        st.info("최근 배당률을 확인할 수 없어요. 자료가 없는 항목은 비워 둡니다.")
    available=set(universe510()[2])|set(SEED_CODES)
    if selected_ticker in available|{"PEP","NKE","LULU","JPM","GOOGL","MCD"}:
        if st.button("이 기업의 실적과 매력도 보기",icon=":material/analytics:"):
            st.switch_page(COMPANY_PAGE,query_params={"ticker":selected_ticker,"via":"div"})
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
            st.write(f"**최근 배당락일:** {selected['최근 배당월']}")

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
            st.bar_chart(compare_df, width="stretch")

        st.divider()
        st.subheader("최근 5개년 연말 기준 배당 요약")
        yearly_df = yearly_table_map.get(selected_ticker, pd.DataFrame())
        st.dataframe(
            yearly_df,
            width="stretch",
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
            st.line_chart(chart_df, width="stretch")

    with tab2:
        st.subheader("1주 / N주 배당금 계산기")
        if pd.isna(selected["현재 배당률(%)"]):
            st.info("현재 배당률을 확인할 수 없어 계산을 보류했습니다.")
        else:
            calc_col1, calc_col2, calc_col3, calc_col4 = st.columns(4)
            with calc_col1:
                shares = st.number_input("보유 주식 수", min_value=1.0, value=1.0, step=1.0, key="div_calc_shares")
            with calc_col2:
                purchase_price = st.number_input(
                    "매수가($, 1주당)",
                    min_value=0.01,
                    value=float(selected["현재가"]) if pd.notna(selected["현재가"]) and selected["현재가"] > 0 else 100.0,
                    step=0.5,
                    key="div_calc_purchase_price_"+selected_ticker,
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


# V5 · 첫 화면. 지표를 조회할 때 기존 종목 전체를 불러오지 않는다.
from html import escape
from base64 import b64encode

FED = "https://www.federalreserve.gov"
# 발표일, 하한(bp), 상한(bp), 변동 폭(bp). 연준 성명서에서 확인한 고정 기록.
MEETINGS = [
    ("2026-12-09", 400, 425, 25),
    ("2026-10-28", 375, 400, 0),
    ("2026-09-16", 375, 400, 25),
    ("2026-07-29", 350, 375, 0),
    ("2026-06-17", 350, 375, 0),
]


@st.cache_data(ttl=1800, show_spinner=False)
def overview_data():
    symbols = ["^GSPC", "^IXIC", "^DJI", "^TNX"]
    tables = []
    for period in ("1y", "5d"):
        try:
            frame = yf.download(symbols, period=period, interval="1d", auto_adjust=False,
                                progress=False, threads=True, timeout=8)
            if frame is None or frame.empty or not isinstance(frame.columns, pd.MultiIndex):
                continue
            frame.index = pd.to_datetime(frame.index).tz_localize(None).normalize()
            tables.append(frame[~frame.index.duplicated(keep="last")])
        except Exception:
            continue
    if not tables:
        return {}
    frame = tables[-1].combine_first(tables[0]).sort_index() if len(tables)>1 else tables[0].sort_index()
    result = {}
    for sym in symbols:
        try:
            values = get_hist_series(frame, "Close", sym).dropna()
            if values.empty:
                continue
            end = values.index[-1]
            values = values.loc[values.index > end - timedelta(weeks=52)]
            price = float(values.iloc[-1])
            high_series = get_hist_series(frame, "High", sym).reindex(values.index).dropna()
            change = None
            if len(values) > 1 and values.iloc[-2] and (end-values.index[-2]).days<=5:
                old = float(values.iloc[-2])
                change = (price-old)*100 if sym == "^TNX" else (price/old-1)*100
            gap = None
            if len(high_series)>200 and end in high_series.index and high_series.max()>0:
                gap = (price/high_series.max()-1)*100
            result[sym] = dict(price=price, day=end.strftime("%Y-%m-%d"), delta=change,
                               line=values.tail(60).tolist(), gap=gap,
                               history=period_history(values))
        except (ValueError, TypeError, IndexError, KeyError, AttributeError):
            continue
    return result


STYLE = """
<style>
[data-testid="stMainBlockContainer"]{padding-top:3.9rem;max-width:1510px}
[data-testid="stSidebar"] [data-testid="stSidebarNav"]{padding-top:1.3rem}
.vfive{--line:color-mix(in srgb,currentColor 16%,transparent);--quiet:color-mix(in srgb,currentColor 72%,transparent);--tint:color-mix(in srgb,#7790a6 6%,transparent);font-family:"Segoe UI","Malgun Gothic",sans-serif;font-variant-numeric:tabular-nums;line-height:1.5;word-break:keep-all}
.vfive .head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:20px}
.vfive .title{font-size:31px;font-weight:750;letter-spacing:-1.3px}
.vfive .sub{color:var(--quiet);font-size:13px}
.vfive .kicker{font-size:11px;font-weight:750;letter-spacing:2px;color:#219f91;margin-bottom:3px}
.vfive .grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.vfive .box{border:1px solid var(--line);border-radius:17px;padding:19px 21px;background:var(--tint);min-width:0}
.vfive .name{font-size:15px;font-weight:650;display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
.vfive .num{font-size:clamp(24px,2vw,32px);font-weight:650;letter-spacing:-.8px;margin:5px 0}
.vfive .tag{border-radius:7px;background:var(--tint);font-size:13px;letter-spacing:0;font-weight:600;padding:3px 7px;display:inline-block;vertical-align:middle}
.vfive .spark{display:block;height:54px;width:100%;margin:7px 0;object-fit:fill}
.vfive .gauge{position:relative;margin:12px 0 10px;border-radius:6px;background:linear-gradient(90deg,#ed8170,#ecb765,#9babbc,#35b9a6);height:6px}
.vfive .pin{position:absolute;top:-4px;height:14px;width:4px;margin-left:-2px;border-radius:4px;background:currentColor;box-shadow:0 0 0 2px var(--background-color)}
.vfive .spread{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
.vfive .fed{display:grid;grid-template-columns:1fr 2fr;gap:14px;margin-top:14px}
.vfive .focus{background:linear-gradient(125deg,#14383a,#13252f);color:#f4fcff;display:flex;flex-direction:column;justify-content:center}
.vfive .focus .sub{color:#b9d4d6}
.vfive .focus .kicker,.vfive .focus a{color:#73e6ce}
.vfive a{color:inherit;text-underline-offset:3px;font-size:13px}
.vfive .row{display:grid;grid-template-columns:1fr 1.3fr 1fr auto;align-items:center;gap:6px;padding:8px 0;border-top:1px solid var(--line);font-size:14px}
.vfive .row:last-child{padding-bottom:0}
.vfive{container-type:inline-size}
.vfive .box{padding:16px 19px}
.vfive .num{line-height:1.28;margin:7px 0}
.vfive .hist{margin-top:10px;padding-top:7px;border-top:1px solid var(--line);display:grid;gap:5px}
.vfive .point{display:grid;grid-template-columns:1.35fr 1fr minmax(62px,.85fr);align-items:baseline;gap:4px;font-size:14px;white-space:nowrap}
.vfive .point .when{font-size:13px}
.vfive .when small{font-size:12px;margin-left:6px;color:var(--quiet)}
.vfive .point b,.vfive .point .move{text-align:right;font-weight:600}
.vfive .point .move{font-size:13px}
.vfive .up{color:#c63348}
.vfive .down{color:#2267c2}
.vfive .tag.up{background:rgba(222,60,82,.1)}
.vfive .tag.down{background:rgba(64,137,247,.11)}
.vfive .aux{display:flex;flex-direction:column}
.vfive .aux .hist{margin-top:auto}
.vfive .aux .subline{font-size:12px;margin:1px 0 6px;color:var(--quiet)}
.vfive .tag{white-space:nowrap}
.vfive .date{font-weight:450;font-size:12px;color:var(--quiet)}
.vfive .h52{display:flex;align-items:baseline;gap:10px;color:var(--quiet);font-size:13px}
@media(prefers-color-scheme:dark){.vfive .up{color:#ff909a}.vfive .down{color:#83b6ff}}
@container(max-width:980px){.vfive .box{padding:14px}.vfive .point{font-size:13px}.vfive .when small{font-size:11px;margin-left:3px}.vfive .grid{gap:10px}.vfive .date{font-size:11px}}
@container(max-width:845px){.vfive .grid{grid-template-columns:repeat(2,minmax(0,1fr))}.vfive .fed{grid-template-columns:1fr}}
@container(max-width:556px){.vfive .grid{grid-template-columns:1fr}}
@container(max-width:255px){.vfive .point{font-size:12px}.vfive .when small{display:block;margin:0}.vfive .name{font-size:14px}}
@media(max-width:1050px){.vfive .fed{grid-template-columns:1fr}}
@media(max-width:590px){.vfive .grid{grid-template-columns:1fr}.vfive .box{padding:16px}.vfive .row{font-size:12px;grid-template-columns:1fr 1.25fr .72fr auto}.vfive .row a{font-size:11px}}

/* The three market indices always share one row. Other cards keep their responsive layout. */
.vfive .short-note{display:none}
.vfive .indicators{margin-top:14px}
.vfive .grid.indices{grid-template-columns:repeat(3,minmax(0,1fr))}
@container (max-width:980px){
  .vfive .indicators{margin-top:10px}
}
@container (min-width:557px) and (max-width:845px){
  .vfive .indicators .aux:first-child{grid-column:1/-1}
}
@container (max-width:845px){
  .vfive .head{gap:4px 14px;margin-bottom:12px}
  .vfive .title{font-size:clamp(22px,5.8cqi,27px);letter-spacing:-1px}
  .vfive .kicker{font-size:10px;margin:0}
  .vfive .long-note{display:none}
  .vfive .short-note{display:inline}
  .vfive .head .sub{font-size:12px}
  .vfive .indices{gap:clamp(5px,1.6cqi,10px)}
  .vfive .indices .box{padding:11px clamp(4px,1.5cqi,12px);border-radius:13px;text-align:center}
  .vfive .indices .name{display:grid;grid-template-columns:minmax(0,1fr);gap:1px;font-size:clamp(12px,3.6cqi,15px);line-height:1.4;white-space:nowrap;letter-spacing:-.45px}
  .vfive .indices .date{font-size:clamp(10px,2.85cqi,12px);letter-spacing:0}
  .vfive .indices .num{font-size:clamp(15px,4.65cqi,24px);line-height:1.25;white-space:nowrap;margin:6px 0;letter-spacing:-.55px}
  .vfive .indices .tag{display:table;margin:4px auto 0;padding:2px 6px;font-size:clamp(12px,3.2cqi,14px)}
  .vfive .indices .spark{height:clamp(28px,8cqi,42px);margin:7px 0;font-size:11px;line-height:14px}
  .vfive .indices .h52{flex-direction:column;align-items:center;gap:0;line-height:1.4;font-size:clamp(11px,3cqi,13px)}
  .vfive .indices .h52 b{font-size:clamp(12px,3.4cqi,15px)}
  .vfive .indices .hist{margin-top:7px;padding-top:0;border-top:0;gap:6px}
  .vfive .indices .point{border-top:1px solid var(--line);padding-top:6px;grid-template-columns:minmax(0,1fr);gap:1px;line-height:1.35}
  .vfive .indices .point .when{font-size:clamp(11px,3cqi,13px);letter-spacing:-.35px;color:var(--quiet)}
  .vfive .indices .when small{font-size:inherit;color:inherit;letter-spacing:0;margin-left:4px}
  .vfive .indices .point b,.vfive .indices .point .move{text-align:center;font-size:clamp(12px,3.55cqi,15px)}
  .vfive .indices .point b{font-weight:500}
}
@container (min-width:488px) and (max-width:845px){
  .vfive .indices .point{grid-template-columns:1fr auto;gap:2px 4px}
  .vfive .indices .point .when{grid-column:1/-1}
  .vfive .indices .point b,.vfive .indices .point .move{font-size:clamp(12px,2.35cqi,14px)}
}
@container (max-width:318px){
  .vfive .indices .box{padding:9px 2px}
  .vfive .indices .name{font-size:11px}
  .vfive .indices .point .when{font-size:10.5px}
  .vfive .indices .num{font-size:clamp(12px,4.8cqi,15px)}
  .vfive .indices .tag{font-size:11px}
  .vfive .indices .h52{font-size:10.5px}
}
@container (max-width:264px){
  .vfive .indices .when small{display:block;margin:0}
  .vfive .indices .name{font-size:10px}
  .vfive .indices .date{font-size:9px}
  .vfive .indices .point b,.vfive .indices .point .move{font-size:11px}
}
</style>
"""


def spark(values, color):
    if len(values)<2:
        return '<div class="spark sub">차트 데이터 부족</div>'
    lo, hi = min(values), max(values)
    xy = [(4 + i * 392/(len(values)-1), 30 if hi==lo else 54-48*(v-lo)/(hi-lo))
          for i, v in enumerate(values)]
    pts = " ".join(f"{x:.2f},{y:.2f}" for x,y in xy)
    # A self-contained image keeps chart markup out of the HTML sanitizer.
    graphic = f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="60" viewBox="0 0 400 60" preserveAspectRatio="none">
    <defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="{color}" stop-opacity=".28"/>
    <stop offset="1" stop-color="{color}" stop-opacity=".015"/></linearGradient></defs>
    <polygon points="4,60 {pts} 396,60" fill="url(#fill)"/>
    <polyline points="{pts}" fill="none" stroke="{color}" stroke-linejoin="round" stroke-linecap="round" stroke-width="2.35"/>
    <circle cx="396" cy="{xy[-1][1]:.2f}" r="3.5" fill="{color}"/></svg>"""
    encoded = b64encode(graphic.encode("utf-8")).decode("ascii")
    description = f"최근 {len(values)}거래일 · {values[0]:,.2f} → {values[-1]:,.2f}"
    return f'<img class="spark" title="{description}" alt="{description}" src="data:image/svg+xml;base64,{encoded}">'


def direction(number):
    if number is None or abs(number)<1e-8:
        return ""
    return "up" if number>0 else "down"


def comparison_rows(current, history, unit="index"):
    rows = []
    for key, label in (("week","1주 전"), ("month","1개월 전")):
        stamp, old = history.get(key, (None, None))
        date = f'<small title="{stamp}">{stamp[5:].replace("-", "/")}</small>' if stamp else ""
        past = move = "—"
        change = None
        if current is not None and old is not None:
            if unit == "bp":
                past, change = f"{old:.3f}%", round((current-old)*100, 1)
                move = f"{change:+.1f}bp"
            elif unit == "won":
                past, change = f"₩{old:,.2f}", round(current-old, 2)
                move = f"{change:+,.2f}원"
            elif unit == "score":
                past, change = f"{old:.1f}", round(current-round(old,1), 1)
                move = f"{change:+.1f}점"
            elif old>0:
                past, change = f"{old:,.2f}", round((current/old-1)*100, 2)
                move = f"{change:+.2f}%"
            if change == 0:
                move = move.lstrip("+-")
        rows.append(f'<div class="point"><span class="when">{label}{date}</span>'
                    f'<b>{past}</b><span class="move {direction(change)}">{move}</span></div>')
    return '<div class="hist">'+"".join(rows)+'</div>'


def overview_card(label, value, day, content, flag="", aux=False):
    extra = " aux" if aux else ""
    return (f'<div class="box{extra}"><div class="name">{label}<span class="date">{escape(str(day))}</span></div>'
            f'<div class="num">{value} {flag}</div>{content}</div>')


def index_card(data, sym, title, color):
    item = data.get(sym)
    bond = sym == "^TNX"
    if not item:
        return overview_card(title, "—", "", '<div class="sub">데이터 미수신</div>',aux=bond)
    delta, gap, price = item["delta"], item["gap"], item["price"]
    label = f"{price:.3f}%" if bond else f"{price:,.2f}"
    pct = "" if delta is None else (f"{delta:+.1f}bp" if bond else f"{delta:+.2f}%")
    flag = f'<span class="tag {direction(delta)}">{pct}</span>' if pct else ""
    if bond:
        body = '<div class="subline">금리 변동 폭 · 1bp = 0.01%p</div>'
    else:
        body = spark(item["line"], color)
        note = f"52주 고점 대비 <b>{gap:+.2f}%</b>" if gap is not None else "52주 데이터 부족"
        body += f'<div class="h52">{note}</div>'
    body += comparison_rows(price, item["history"], "bp" if bond else "index")
    return overview_card(title, label, item["day"], body, flag, aux=bond)


def policy_panel():
    rows = ""
    for day, low, high, move in MEETINGS:
        href = FED+"/newsevents/pressreleases/monetary"+day.replace("-","")+"a.htm"
        label = f"{move:+d}bp" if move else "동결"
        rows += f'<div class="row"><span>{day}</span><b>{low/100:.2f}–{high/100:.2f}%</b><span>{label}</span><a href="{href}" target="_blank" rel="noopener noreferrer">성명서 ↗</a></div>'
    day, low, high, _ = MEETINGS[0]
    total = sum(row[3] for row in MEETINGS)
    return f"""<div class="fed"><div class="box focus">
    <div class="kicker">FEDERAL RESERVE</div><div class="name">미국 기준금리</div>
    <div class="num">{low/100:.2f}–{high/100:.2f}%</div>
    <div class="sub">{day} 발표 기준 · 고정 기록</div>
    <div style="margin:18px 0">2026년 6–12월 누적　<b>{total:+d}bp</b></div>
    <a href="{FED}/monetarypolicy/fomccalendars.htm" target="_blank" rel="noopener noreferrer">최신 회의 일정 및 결정 확인 ↗</a></div>
    <div class="box"><div class="name" style="margin-bottom:12px">FOMC 결정 이력<span class="sub">미국 발표일 · 목표 범위 · 변동 폭</span></div>{rows}</div></div>"""


def market_home():
    with st.spinner("시장 지표를 확인하고 있어요…"):
        data = overview_data()
        fg = load_fear_and_greed()
        fx = load_usdkrw()
    score = fg.get("value")
    if score is not None and 0 <= score <= 100:
        gauge = (f'<div class="gauge" title="0 공포 · 100 탐욕"><div class="pin" style="left:{score}%"></div></div>'
                 + comparison_rows(score, fg.get("history", {}), "score"))
        mood = overview_card("Fear & Greed",f"{score:.1f}",str(fg["updated"])[:10],gauge,
                             '<span class="tag">'+escape(str(fg["label"]))+'</span>', aux=True)
    else:
        mood = overview_card("Fear & Greed","—","데이터 미수신",'<a href="https://www.cnn.com/markets/fear-and-greed" target="_blank" rel="noopener noreferrer">CNN에서 직접 확인 ↗</a>',aux=True)
    amount, delta = fx["value"], fx["delta"]
    fx_flag = f'<span class="tag {direction(delta)}">{delta:+,.2f}원</span>' if delta is not None else ""
    currency = overview_card("원/달러 환율",f"₩{amount:,.2f}" if amount else "—", fx["updated"],
                             '<div class="subline">1달러당 원화 · 직전 고시 대비</div>' + comparison_rows(amount,fx.get("history",{}),"won"),fx_flag,aux=True)
    indices = [("^GSPC","S&P 500","#2ab5a7"),("^IXIC","나스닥 종합","#8799ef"),("^DJI","다우 산업평균","#e7a653")]
    index_cards = "".join(index_card(data, *entry) for entry in indices)
    other_cards = "".join((mood, index_card(data, "^TNX", "미국 10년물 국채금리", ""), currency))
    dates = {data[sym]["day"] for sym,_,_ in indices if sym in data}
    alert = '<div class="sub" style="margin-bottom:10px">지수별 기준일이 다릅니다. 카드 상단의 날짜를 확인하세요.</div>' if len(dates)>1 else ""
    st.html(f"""<div class="vfive">
    <div class="head"><div><div class="kicker">US MARKETS　/　V5.12</div>
    <div class="title">미국 시장 한눈에</div></div>
    <div class="sub">최근 최대 60거래일 추이<span class="long-note"> · 상단은 전일 대비 · 하단은 해당 시점부터의 변동</span><span class="short-note"> · 등락은 전일 대비</span></div></div>
    {alert}<div class="grid indices">{index_cards}</div>
    <div class="grid indicators">{other_cards}</div>{policy_panel()}</div>""")
    st.caption("각 카드의 기준일에서 7일 전과 한 달 전을 비교합니다. 휴장일은 직전 거래일을 사용하며, 공포·탐욕 지수는 CNN이 제공하는 비교값을 사용합니다.")
    st.caption("시세에는 지연이 있을 수 있습니다. FOMC 이력은 고정 자료입니다.")
    if st.button("시장 지표 다시 조회", icon=":material/refresh:"):
        overview_data.clear()
        load_fear_and_greed.clear()
        load_usdkrw.clear()
        st.rerun()


# V5.12 — 선택 기업의 주당순이익과 실적을 보여준다.
import math

FUND_STYLE = """
<style>
.f56 .peerline{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.f56 .peertag{border:1px solid var(--rule);background:var(--tile);padding:4px 10px;font-size:13px;line-height:1.25;letter-spacing:.2px;border-radius:8px;font-weight:650}
.f56 .peerline .sub{margin-right:4px}
.f56 .estrip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:1px solid var(--rule);border-radius:15px;overflow:hidden;margin:9px 0 7px;background:var(--tile)}
.f56 .ecell{padding:13px 6% 12px;text-align:left;line-height:1.25}
.f56 .ecell+.ecell{border-left:1px solid var(--rule)}
.f56 .ecell:nth-child(3){background:rgba(39,191,169,.07)}
.f56 .estrip.with-estimate{grid-template-columns:repeat(4,minmax(0,1fr))}
.f56 .ecell.estimate58{background:rgba(150,129,231,.12);border-left:1px dashed #a592ee}
.f56 .estimate58 .sub{font-weight:700}
.f56 .estimate58 .trend{font-weight:500}
.f56 .esource+.esource{margin-top:3px}
@container(max-width:560px){
.f56 .with-estimate .ecell{padding:10px 5px;min-width:0}
.f56 .with-estimate .ecell b{font-size:clamp(13px,4.15cqi,19px);letter-spacing:-.4px}
.f56 .with-estimate .ecell .sub,.f56 .with-estimate .ecell .trend{font-size:clamp(10px,3cqi,12px);white-space:nowrap;letter-spacing:-.3px}
}
@container(max-width:281px){.f56 .estrip.with-estimate{grid-template-columns:1fr 1fr}}

.f56 .ecell b{display:block;font-weight:700;font-size:clamp(19px,3.2cqi,27px);margin-top:4px}
.f56 .etrack{position:relative;overflow:hidden;margin:9px 0 5px;height:7px;background:rgba(128,145,164,.18);border-radius:4px}
.f56 .etrack div,.f56 .etrack i{position:absolute;height:100%;border-radius:4px}
.f56 .etrack i{width:1px;background:var(--rule)}
.f56 .esource{font-size:12px;color:var(--soft)}
.f56 .esource a{color:inherit;text-underline-offset:3px}
@container(max-width:560px){
 .f56 .peerline{gap:4px}.f56 .peertag{font-size:12px;padding:4px 6px}
 .f56 .ecell{padding:10px 8px}.f56 .ecell b{font-size:clamp(15px,4.6cqi,20px)}
 .f56 .esource{font-size:11px}.f56 .ecell .trend{font-size:11px}
 .f56 .etrack{height:6px;margin:8px 0 4px}
}

.f56{font-family:"Segoe UI","Malgun Gothic",sans-serif;line-height:1.45;letter-spacing:-.02em;font-variant-numeric:tabular-nums;word-break:keep-all;container-type:inline-size;--rule:color-mix(in srgb,currentColor 15%,transparent);--soft:color-mix(in srgb,currentColor 74%,transparent);--tile:rgba(125,146,170,.064)}
.f56 .eyebrow{font-size:11px;font-weight:750;letter-spacing:1.6px;color:#20a997}
.f56 .h{font-size:clamp(25px,3vw,32px);font-weight:750;letter-spacing:-1px}
.f56 .sub{font-size:13px;color:var(--soft)}
.f56 .band{display:flex;gap:8px 16px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.f56 .head{font-size:19px;font-weight:700}
.f56 .quote{display:grid;grid-template-columns:1.32fr 1fr 1fr 1fr;gap:0;background:linear-gradient(118deg,#103b3b,#172634);color:#f4fffd;border-radius:16px;padding:17px 8px}
.f56 .quote>div{padding:0 clamp(8px,2.2cqi,30px);border-left:1px solid #ffffff29}
.f56 .quote>div:first-child{border:0}
.f56 .quote small{display:block;color:#bbd7d7;font-size:13px}
.f56 .quote b{display:block;margin-top:3px;font-size:clamp(19px,2.2cqi,27px);line-height:1.22}
.f56 .quote>div:first-child b{color:#74e3ca}
.f56 .cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:12px 0}
.f56 .tile{border:1px solid var(--rule);border-radius:16px;background:var(--tile);padding:17px;min-width:0}
.f56 .label{font-size:14px;font-weight:600}
.f56 .big{font-size:clamp(21px,2.1cqi,28px);font-weight:700;letter-spacing:-.8px;margin:6px 0 1px;line-height:1.26}
.f56 .trend{font-size:13px;font-weight:600;min-height:19px}
.f56 .plus{color:#c8374b}.f56 .minus{color:#2464b9}
@media(prefers-color-scheme:dark){.f56 .plus{color:#ff929e}.f56 .minus{color:#82b6ff}}
.f56 .mini{display:flex;gap:6px;align-items:stretch;margin-top:14px}
.f56 .barcol{flex:1;text-align:center;min-width:0}
.f56 .rail{height:63px;position:relative;border-radius:5px;background:color-mix(in srgb,currentColor 4%,transparent);overflow:hidden}
.f56 .bar{position:absolute;left:0;width:100%;border-radius:4px}
.f56 .year{font-size:11px;display:block;margin-top:4px;color:var(--soft)}
.f56 .story{border-left:3px solid #24b6a1;padding:9px 13px;margin:0 0 4px;background:rgba(44,173,154,.07);border-radius:0 9px 9px 0;font-size:14px;line-height:1.7}
@container(max-width:880px){.f56 .cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@container(max-width:560px){
.f56 .quote{grid-template-columns:1fr 1fr;gap:13px 0;padding:14px 5px}
.f56 .quote>div{padding:0 11px}.f56 .quote>div:nth-child(3){border:0}
.f56 .quote small,.f56 .trend,.f56 .sub{font-size:12px}
.f56 .tile{padding:12px 10px;border-radius:12px}
.f56 .cards{gap:8px}.f56 .big{font-size:clamp(16px,5.15cqi,23px)}
.f56 .mini{gap:4px;margin-top:9px}.f56 .rail{height:44px}
.f56 .label{font-size:13px}.f56 .year{font-size:10px}
.f56 .story{font-size:13px}.f56 .head{font-size:17px}
}
</style>
"""

# 오프라인에서도 첫 화면을 확인할 수 있도록 Apple 10-K의 연간 수치만 포함.
# 순서: 회계연도, 매출, 영업이익, 순이익, 영업현금흐름, 유형자산 취득 지출 (백만 USD)
APPLE_REPORTS = [
    (2023,383285,114301,96995,110543,10959),
    (2024,391035,123216,93736,118254,9447),
    (2025,416161,133050,112010,111482,12715),
    (2026,478834,158063,132175,145097,9041),
]
APPLE_LINK = "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm"
BANK_CODES = {"JPM","BAC","WFC","C","GS","MS","USB","PNC","TFC","BK","SCHW"}

def number56(v):
    try:
        f = float(v)
        return f if math.isfinite(f) else None
    except (ValueError,TypeError,OverflowError):
        return None


def percent56(a,b):
    return a/b*100 if a is not None and b is not None and b>0 else None


def row56(frame, date, *keys):
    if date not in frame.columns:
        return None
    for key in keys:
        if key in frame.index:
            value=number56(frame.loc[key,date])
            if value is not None:
                return value
    return None


def get_statement56(ticker, field):
    try:
        frame = getattr(ticker,field)
        return frame if isinstance(frame,pd.DataFrame) else pd.DataFrame()
    except Exception:
        return pd.DataFrame()


def annual56(profit, flows, sheet):
    annual=[]
    for dt in sorted(profit.columns):
        revenue = row56(profit,dt,"Total Revenue","Operating Revenue")
        net = row56(profit,dt,"Net Income")
        if revenue is None and net is None:
            continue
        operating=row56(profit,dt,"Operating Income","Total Operating Income As Reported")
        free=row56(flows,dt,"Free Cash Flow")
        if free is None:
            cfo=row56(flows,dt,"Operating Cash Flow")
            capex=row56(flows,dt,"Capital Expenditure")
            if cfo is not None and capex is not None:
                free=cfo-abs(capex)
        eq=row56(sheet,dt,"Common Stock Equity")
        profit_common=row56(profit,dt,"Net Income Common Stockholders")
        roe=None
        year=pd.Timestamp(dt).year
        if annual and annual[-1]["year"]==year-1 and annual[-1]["equity"] and eq and eq>0 and annual[-1]["equity"]>0:
            roe=percent56(profit_common,(annual[-1]["equity"]+eq)/2)
        annual.append(dict(year=year,month=pd.Timestamp(dt).month, revenue=revenue,net=net,
                           operating=operating,margin=percent56(operating,revenue),fcf=free,
                           roe=roe,equity=eq,nii=row56(profit,dt,"Net Interest Income"),
                           debt=row56(sheet,dt,"Total Debt"),assets=row56(sheet,dt,"Total Assets")))
    return annual[-4:]


@st.cache_data(ttl=3600,show_spinner=False,max_entries=100)
def company56(symbol):
    ticker=yf.Ticker(symbol)
    profit=get_statement56(ticker,"income_stmt")
    flows=get_statement56(ticker,"cashflow")
    sheet=get_statement56(ticker,"balance_sheet")
    series=annual56(profit,flows,sheet)
    static=False
    if symbol=="AAPL" and not series:
        static=True
        series=[dict(year=y,month=9,revenue=r*1e6,operating=o*1e6,net=n*1e6,
                     margin=percent56(o,r),fcf=(cash-cap)*1e6)
                for y,r,o,n,cash,cap in APPLE_REPORTS]
    return series,static


def company59(symbol):
    quote=quote59(symbol)
    series,static=company56(symbol)
    industry=quote["industry"]
    bank=symbol in BANK_CODES or industry.startswith("Banks")
    financial=bank or symbol=="BRK-B" or industry.startswith("Insurance")
    return dict(**quote,ticker=symbol,annual=series,static=static,bank=bank,financial=financial,currency="USD")


def show56(value,kind):
    if value is None:
        return "—"
    if kind=="cash":
        return f"{value/1e8:,.1f}억"
    if kind=="percent":
        return f"{value:,.1f}%"
    if kind=="multiple":
        return f"{value:,.1f}배"
    return f"${value:,.2f}"


def delta56(now,old,kind):
    if now is None or old is None:
        return "비교 자료 없음",""
    if kind=="percent":
        change=now-old
        unit="%p"
    elif old<=0 or now<0:
        if old<0 and now>0:
            return "양수 전환","plus"
        if old>0 and now<0:
            return "음수 전환","minus"
        return ("전년보다 증가","plus") if now>old else ("전년보다 감소","minus") if now<old else ("변동 없음","")
    else:
        change=(now/old-1)*100
        unit="%"
    if abs(change)<0.05:
        return "약 0.0"+unit,""
    return f"{change:+,.1f}{unit}", "plus" if change>0 else "minus"


def metrics56(item):
    keys=[("revenue","매출","cash"),("net","순이익","cash")]
    if item["financial"]:
        keys.extend([("roe","보통주 ROE","percent"),("nii","순이자이익","cash") if item["bank"] else ("assets","총자산","cash")])
    else:
        keys.extend([("margin","영업이익률","percent"),("fcf","잉여현금흐름","cash")])
    return keys


def bars56(rows,key,kind):
    vals=[r.get(key) for r in rows]
    nums=[x for x in vals if x is not None]
    lo=min([0]+nums)
    hi=max([0]+nums)
    scale=(hi-lo) or 1
    zero=-lo/scale*100
    out=[]
    for i,(r,val) in enumerate(zip(rows,vals)):
        mark='<span style="position:absolute;inset:30% 0">—</span>'
        if val is not None:
            pos=(val-lo)/scale*100
            base=min(pos,zero)
            color=("#28bca5" if i==len(rows)-1 else "#559eaf99") if val>=0 else "#dc916b"
            mark=f'<span class="bar" style="bottom:{base:.3f}%;height:{abs(pos-zero):.3f}%;background:{color}"></span>'
        tip=f"{r['year']} · {show56(val,kind)}"
        out.append(f'<div class="barcol" title="{tip}" aria-label="{tip}"><div class="rail">{mark}</div><span class="year">{r["year"]}</span></div>')
    return '<div class="mini">'+"".join(out)+'</div>'


def primary56(data,previous=None):
    annual=data["annual"]
    head=f'<div class="head">{escape(data["ticker"])} · 최근 시세</div>'
    note="미국 기준 "+data["when"] if data["when"] else "시세 기준일 미확인"
    if data["price"] is None:
        note="시세를 불러오지 못했습니다"
    cells=[("주가","price","usd"),("EPS · 최근 12개월","eps","usd"),("PER · 최근 12개월","pe","multiple"),("PBR","pbr","multiple")]
    quote=''.join(f'<div><small>{name}</small><b>{show56(data[key],unit)}</b></div>' for name,key,unit in cells)
    st.html(f'<div class="f56"><div class="band" style="margin-bottom:9px">{head}<div class="sub">{note}</div></div><div class="quote">{quote}</div></div>')
    if data["flags"]:
        notes=[x for x in data["flags"] if x not in ("저장 EPS","저장 주당순자산","저장 추정치")]
        st.caption(" · ".join(notes))
    panel=st.empty()
    report, status=load_eps57(data["ticker"])
    forecast=data["forecast"] if report and report[3]<2027 else None
    cache=board_cache510()
    with cache["lock"]:
        if report:
            cache["reports"][data["ticker"]]=report
        if data["when"] and data["when"]>=cache["quotes"].get(data["ticker"],{}).get("when",""):
            cache["quotes"][data["ticker"]]=data
    if previous is not None:
        # Refresh the displayed row once when detail data is newer than the list.
        total,_,_,parts,_=score59(data,report)
        updated=(data["ticker"],data["when"],data["price"],parts[0][1],total)
        shown=tuple(previous[k] for k in ("t","day","price","drop","score"))
        if updated!=shown and data["when"]>=previous["day"] and st.session_state.get("sync511")!=updated:
            st.session_state.sync511=updated
            st.session_state.focus511=True
            st.rerun()
    panel.html(eps_panel57(data["ticker"],report,status,forecast))
    render_score59(data,report)
    if not annual:
        st.warning("연간 재무제표를 불러오지 못했습니다. 다른 기업을 선택하거나 아래에서 다시 조회하세요.")
        return
    last=annual[-1]
    prev=annual[-2] if len(annual)>=2 and annual[-2]["year"]==last["year"]-1 else {}
    tiles=[]
    for key,title,kind in metrics56(data):
        diff,tone=delta56(last.get(key),prev.get(key),kind)
        trend=("전년 대비 " if tone else "")+diff
        tiles.append(f'<div class="tile"><div class="label">{title}</div><div class="big">{show56(last.get(key),kind)}</div><div class="trend {tone}">{trend}</div>{bars56(annual,key,kind)}</div>')
    facts=[]
    if prev:
        r=last.get("revenue")
        p=prev.get("revenue")
        if p and p>0 and r is not None:
            diff=(r/p-1)*100
            facts.append("매출은 전년과 비슷합니다." if abs(diff)<.05 else f"매출은 전년보다 {abs(diff):.1f}% "+("늘었습니다." if diff>0 else "줄었습니다."))
        key="roe" if data["financial"] else "margin"
        if last.get(key) is not None and prev.get(key) is not None:
            delta=last[key]-prev[key]
            field="보통주 ROE는 " if data["financial"] else "영업이익률은 "
            facts.append(field+("전년과 비슷합니다." if abs(delta)<.05 else f"{abs(delta):.1f}%p "+("올랐습니다." if delta>0 else "내렸습니다.")))
        if not data["financial"] and last.get("fcf") is not None and last.get("revenue") and last["revenue"]>0:
            per=100*last["fcf"]/last["revenue"]
            if per>0:
                facts.append(f'매출 100달러당 잉여현금흐름은 {per:.1f}달러입니다.')
    story=f'<div class="story">{" ".join(facts)}</div>' if facts else ''
    label=f'{last["year"]}년 {last["month"]}월 결산'
    st.html(f'<div class="f56"><div class="band"><div class="head">연간 실적</div><div class="sub">{label} · 금액 단위는 억 {escape(data["currency"])}</div></div><div class="cards">{"".join(tiles)}</div>{story}</div>')
    if data["static"]:
        st.caption(f'연간 자료 수신이 지연되어 [애플 공시]({APPLE_LINK})를 바탕으로 저장한 2023~2026년 수치를 표시합니다.')
    if data["financial"]:
        st.caption("금융사에는 영업이익률과 잉여현금흐름 대신 보통주 ROE와 순이자이익 또는 총자산을 표시합니다.")


def filing57(facts, cik):
    """Use comparable annual values from one filing, never concatenate old split bases."""
    by_filing={}
    for row in facts:
        if row.get("form") not in ("10-K","10-K/A") or row.get("fp")!="FY":
            continue
        try:
            start=datetime.strptime(row["start"],"%Y-%m-%d")
            end=datetime.strptime(row["end"],"%Y-%m-%d")
            filed=datetime.strptime(row["filed"],"%Y-%m-%d")
            acc=row["accn"]
            fy=int(row["fy"])
            value=float(row["val"])
            if not 330<=(end-start).days<=380 or not math.isfinite(value):
                continue
            if not re.fullmatch(r"\d{10}-\d{2}-\d{6}",acc) or end>filed:
                continue
            by_filing.setdefault((filed,acc,fy),{}).setdefault(end,set()).add(value)
        except (ValueError,KeyError,TypeError,OverflowError):
            continue
    choices=[]
    for (filed,acc,fy),dates in by_filing.items():
        ends=sorted(dates)[-3:]
        if len(ends)!=3 or any(len(dates[e])!=1 for e in ends):
            continue
        if any(not 330<=(b-a).days<=380 for a,b in zip(ends,ends[1:])):
            continue
        if abs(ends[-1].year-fy)>1:
            continue
        choices.append((ends[-1],filed,(int(cik),acc,filed.date().isoformat(),fy,
                                         tuple(next(iter(dates[e])) for e in ends))))
    return max(choices)[2] if choices else None


# Tickers are a curated guide to competing product lines, not an investment ranking.
PEERS57 = {
    "DELL":"HPQ HPE SMCI",
    "NKE":"LULU ONON DECK", "LULU":"NKE DECK ONON",
    "AAPL":"GOOGL MSFT DELL", "MSFT":"AMZN GOOGL ORCL", "NVDA":"AMD AVGO INTC",
    "GOOGL":"META MSFT AMZN", "AMZN":"WMT MSFT GOOGL", "AVGO":"NVDA AMD MRVL",
    "META":"GOOGL SNAP PINS", "LLY":"NVO MRK ABBV", "BRK-B":"CB PGR MKL",
    "TSLA":"GM F RIVN", "MU":"SNDK 000660.KS 005930.KS", "JPM":"BAC WFC C",
    "V":"MA AXP", "AMD":"NVDA INTC AVGO", "JNJ":"ABT MDT MRK", "XOM":"CVX COP SHEL",
    "WMT":"COST TGT AMZN", "MA":"V AXP", "ABBV":"LLY MRK AMGN", "CSCO":"ANET HPE",
    "COST":"WMT BJ TGT", "PLTR":"SNOW AI ORCL", "PG":"CL KMB UL", "CVX":"XOM COP SHEL",
    "KO":"PEP KDP MNST", "PANW":"CRWD FTNT ZS", "GE":"RTX SAF.PA RR.L",
    "MRK":"PFE LLY ABBV", "HD":"LOW", "UNH":"ELV CI CVS", "BAC":"JPM WFC C",
    "PM":"BTI MO", "RTX":"GE LMT NOC", "INTC":"AMD TSM NVDA", "AMGN":"ABBV GILD REGN",
    "IBM":"ACN MSFT ORCL", "TMO":"DHR A WAT", "NFLX":"DIS AMZN GOOGL",
    "CAT":"DE 6301.T", "TXN":"ADI NXPI MCHP", "CRWD":"PANW S FTNT",
    "AMAT":"LRCX KLAC 8035.T", "GS":"MS JPM BAC", "LIN":"APD AI.PA",
    "DIS":"NFLX CMCSA AMZN", "WFC":"JPM BAC C", "LRCX":"AMAT 8035.T KLAC",
    "ORCL":"MSFT AMZN SAP", "MCD":"YUM QSR WEN", "ANET":"CSCO HPE",
    "PEP":"KO KDP MDLZ","SBUX":"MCD BROS","VZ":"T TMUS","TSM":"INTC 005930.KS",
    "GILD":"ABBV MRK","MS":"GS JPM","ABT":"MDT JNJ","KLAC":"AMAT LRCX",
}
# CIK, accession, filing date, latest fiscal year, three EPS observations oldest first.
EPS57 = {
 'MS': (895421, '0000895421-26-000086', '2026-02-19', 2025, (5.18, 7.95, 10.21)),
 'DELL': (1571996, '0001571996-26-000008', '2026-03-16', 2026, (4.6, 6.38, 8.68)),
 
 'PEP': (77476,'0000077476-26-000007','2026-02-03',2025,(6.56,6.95,6.0)),
 'NKE': (320187,'0000320187-26-000088','2026-07-15',2026,(3.73,2.16,2.10)),
 'LULU': (1397187,'0001397187-26-000020','2026-03-17',2025,(12.2,14.64,13.26)),
 'AAPL': (320193, '0000320193-26-000026', '2026-11-03', 2026, (6.08, 7.46, 8.98)),
 'ABBV': (1551152, '0001551152-26-000008', '2026-02-20', 2025, (2.72, 2.39, 2.36)),
 'AMAT': (6951, '0001628280-26-078645', '2026-12-11', 2026, (8.61, 8.66, 12.62)),
 'AMD': (2488, '0000002488-26-000018', '2026-02-04', 2025, (0.53, 1.0, 2.65)),
 'AMGN': (318154, '0000318154-26-000010', '2026-02-13', 2025, (12.49, 7.56, 14.23)),
 'AMZN': (1018724, '0001018724-26-000004', '2026-02-06', 2025, (2.9, 5.53, 7.17)),
 'ANET': (1596532, '0001596532-26-000013', '2026-02-17', 2025, (1.65, 2.23, 2.75)),
 'AVGO': (1730168, '0001730168-25-000121', '2025-12-18', 2025, (3.3, 1.23, 4.77)),
 'BAC': (70858, '0000070858-26-000157', '2026-02-25', 2025, (3.05, 3.19, 3.81)),
 'BRK-B': (1067983, '0001193125-26-083899', '2026-03-02', 2025, (44.27, 41.27, 31.04)),
 'CAT': (18230, '0000018230-26-000008', '2026-02-13', 2025, (20.12, 22.05, 18.81)),
 'COST': (909832, '0000909832-26-000093', '2026-10-07', 2026, (16.56, 18.21, 20.76)),
 'CRWD': (1535527, '0001535527-26-000010', '2026-03-05', 2026, (0.3, -0.06, -0.65)),
 'CSCO': (858877, '0000858877-26-000132', '2026-09-02', 2026, (2.54, 2.55, 3.33)),
 'CVX': (93410, '0000093410-26-000078', '2026-02-24', 2025, (11.36, 9.72, 6.63)),
 'DIS': (1744489, '0001744489-26-000066', '2026-11-17', 2026, (2.72, 6.85, 5.63)),
 'GE': (40545, '0000040545-26-000008', '2026-01-29', 2025, (8.36, 5.99, 8.14)),
 'GOOGL': (1652044, '0001652044-26-000018', '2026-02-05', 2025, (5.8, 8.04, 10.81)),
 'GS': (886982, '0000886982-26-000091', '2026-02-25', 2025, (22.87, 40.54, 51.32)),
 'HD': (354950, '0001628280-26-019436', '2026-03-18', 2025, (15.11, 14.91, 14.23)),
 'IBM': (51143, '0000051143-26-000010', '2026-02-24', 2025, (8.14, 6.43, 11.17)),
 'INTC': (50863, '0000050863-26-000011', '2026-01-23', 2025, (0.4, -4.38, -0.06)),
 'JNJ': (200406, '0000200406-26-000016', '2026-02-11', 2025, (13.72, 5.79, 11.03)),
 'JPM': (19617, '0001628280-26-008131', '2026-02-13', 2025, (16.23, 19.75, 20.02)),
 'KO': (21344, '0001628280-26-010047', '2026-02-20', 2025, (2.47, 2.46, 3.04)),
 'LIN': (1707925, '0001628280-26-011430', '2026-02-25', 2025, (12.59, 13.62, 14.61)),
 'LLY': (59478, '0000059478-26-000013', '2026-02-12', 2025, (5.8, 11.71, 22.95)),
 'LRCX': (707549, '0000707549-26-000037', '2026-08-07', 2026, (2.9, 4.15, 5.76)),
 'MA': (1141391, '0001141391-26-000013', '2026-02-11', 2025, (11.83, 13.89, 16.52)),
 'MCD': (63908, '0000063908-26-000035', '2026-02-24', 2025, (11.56, 11.39, 11.95)),
 'META': (1326801, '0001628280-26-003942', '2026-01-29', 2025, (14.87, 23.86, 23.49)),
 'MRK': (310158, '0000310158-26-000063', '2026-02-24', 2025, (0.14, 6.74, 7.28)),
 'MSFT': (789019, '0001193125-26-323660', '2026-07-29', 2026, (11.8, 13.64, 17.95)),
 'MU': (723125, '0000723125-26-000023', '2026-10-09', 2026, (0.7, 7.59, 74.33)),
 'NFLX': (1065280, '0001065280-26-000034', '2026-01-23', 2025, (1.2, 1.98, 2.53)),
 'NVDA': (1045810, '0001045810-26-000021', '2026-02-25', 2026, (1.19, 2.94, 4.9)),
 'ORCL': (1341439, '0001193125-26-277521', '2026-06-22', 2026, (3.71, 4.34, 5.83)),
 'PANW': (1327567, '0001327567-26-000023', '2026-09-10', 2026, (3.64, 1.6, 0.4)),
 'PG': (80424, '0000080424-26-000103', '2026-08-04', 2026, (6.02, 6.51, 6.62)),
 'PLTR': (1321655, '0001321655-26-000011', '2026-02-17', 2025, (0.09, 0.19, 0.63)),
 'PM': (1413329, '0001628280-26-005939', '2026-02-06', 2025, (5.02, 4.52, 7.26)),
 'RTX': (101829, '0000101829-26-000006', '2026-02-06', 2025, (2.23, 3.55, 4.96)),
 'TMO': (97745, '0000097745-26-000018', '2026-02-26', 2025, (15.45, 16.53, 17.74)),
 'TSLA': (1318605, '0001628280-26-003952', '2026-01-29', 2025, (4.3, 2.04, 1.08)),
 'TXN': (97476, '0000097476-26-000059', '2026-02-06', 2025, (7.07, 5.2, 5.45)),
 'UNH': (731766, '0000731766-26-000062', '2026-03-02', 2025, (23.86, 15.51, 13.23)),
 'V': (1403161, '0001403161-26-000134', '2026-11-05', 2026, (9.73, 10.2, 12.32)),
 'WFC': (72971, '0000072971-26-000133', '2026-02-24', 2025, (4.83, 5.37, 6.26)),
 'WMT': (104169, '0000104169-26-000055', '2026-03-13', 2026, (1.91, 2.41, 2.73)),
 'XOM': (34088, '0000034088-26-000045', '2026-02-18', 2025, (8.89, 7.84, 6.7))}
SPECIAL57 = {"V":"A주 희석 EPS", "BRK-B":"B주 환산 EPS"}


def sec57(url,limit=2500000):
    agent=os.getenv("SEC_USER_AGENT") or "StockBuyTimer/5.7 (personal investor; annual statements)"
    req=Request(url,headers={"User-Agent":agent,"Accept":"application/json"})
    with urlopen(req,timeout=6) as res:
        body=res.read(limit+1)
    if len(body)>limit:
        raise ValueError("공시 응답 용량 초과")
    return json.loads(body)


@st.cache_data(ttl=86400,show_spinner=False,max_entries=1)
def ticker_map57():
    entries=sec57("https://www.sec.gov/files/company_tickers.json")
    return {r["ticker"]:int(r["cik_str"]) for r in entries.values()}


@st.cache_data(ttl=86400,show_spinner=False,max_entries=90)
def load_eps57(ticker):
    snapshot=EPS57.get(ticker)
    if ticker in SPECIAL57:
        # Dimensional facts refer to different share classes and may not be aggregated.
        return snapshot,"주식 종류별 공시에서 확인한 저장값"
    try:
        cik=2115436 if ticker=="XOM" else (snapshot[0] if snapshot else ticker_map57().get(ticker))
        if not cik:
            return snapshot,"공시 식별번호 미확인"
        facts=sec57(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/EarningsPerShareDiluted.json")
        if int(facts["cik"])!=cik:
            raise ValueError("공시 기업 불일치")
        parsed=filing57(facts["units"]["USD/shares"],cik)
        if parsed and (snapshot is None or (parsed[3],parsed[2]) >= (snapshot[3],snapshot[2])):
            return parsed,""
    except Exception:
        pass
    return snapshot,"최신 자료 미확인 · 저장한 공시 기준" if snapshot else "3개년 연간 공시를 확인하지 못했습니다."


def eps_delta57(value,old):
    if old is None:
        return "기준 연도",""
    if old>0 and value>=0:
        return delta56(value,old,"eps")
    if value>0 and old<0:
        return "흑자 전환","plus"
    if value<0 and old>=0:
        return "적자 전환","minus"
    if value<0 and old<0:
        if value==old:
            return "변동 없음",""
        return ("적자 축소","plus") if value>old else ("적자 확대","minus")
    return ("손익분기","") if value==0 else ("흑자","plus")


# Yahoo supplies dates for the current/next fiscal years. Use only an annual
# observation whose end date matches the issuer's FY2027, not generic forward EPS.
FY27_ANCHORS = {
 'MS': (2025, '2025-12-31'),
 'DELL': (2026, '2026-01-30'),
 
 'PEP': (2025, '2025-12-27'),
 'NKE': (2026, '2026-05-31'),
 'LULU': (2025, '2026-02-01'),
 'AAPL': (2026, '2026-09-26'),
 'ABBV': (2025, '2025-12-31'),
 'AMAT': (2026, '2026-10-25'),
 'AMD': (2025, '2025-12-27'),
 'AMGN': (2025, '2025-12-31'),
 'AMZN': (2025, '2025-12-31'),
 'ANET': (2025, '2025-12-31'),
 'AVGO': (2025, '2025-11-02'),
 'BAC': (2025, '2025-12-31'),
 'BRK-B': (2025, '2025-12-31'),
 'CAT': (2025, '2025-12-31'),
 'COST': (2026, '2026-08-30'),
 'CRWD': (2026, '2026-01-31'),
 'CSCO': (2026, '2026-07-25'),
 'CVX': (2025, '2025-12-31'),
 'DIS': (2026, '2026-10-03'),
 'GE': (2025, '2025-12-31'),
 'GOOGL': (2025, '2025-12-31'),
 'GS': (2025, '2025-12-31'),
 'HD': (2025, '2026-02-01'),
 'IBM': (2025, '2025-12-31'),
 'INTC': (2025, '2025-12-27'),
 'JNJ': (2025, '2025-12-28'),
 'JPM': (2025, '2025-12-31'),
 'KO': (2025, '2025-12-31'),
 'LIN': (2025, '2025-12-31'),
 'LLY': (2025, '2025-12-31'),
 'LRCX': (2026, '2026-06-28'),
 'MA': (2025, '2025-12-31'),
 'MCD': (2025, '2025-12-31'),
 'META': (2025, '2025-12-31'),
 'MRK': (2025, '2025-12-31'),
 'MSFT': (2026, '2026-06-30'),
 'MU': (2026, '2026-09-03'),
 'NFLX': (2025, '2025-12-31'),
 'NVDA': (2026, '2026-01-25'),
 'ORCL': (2026, '2026-05-31'),
 'PANW': (2026, '2026-07-31'),
 'PG': (2026, '2026-06-30'),
 'PLTR': (2025, '2025-12-31'),
 'PM': (2025, '2025-12-31'),
 'RTX': (2025, '2025-12-31'),
 'TMO': (2025, '2025-12-31'),
 'TSLA': (2025, '2025-12-31'),
 'TXN': (2025, '2025-12-31'),
 'UNH': (2025, '2025-12-31'),
 'V': (2026, '2026-09-30'),
 'WFC': (2025, '2025-12-31'),
 'WMT': (2026, '2026-01-31'),
 'XOM': (2025, '2025-12-31')}
def estimate58(symbol, trends):
    anchor = FY27_ANCHORS.get(symbol)
    if not anchor:
        return None
    fy0, closing = anchor
    target = datetime.fromisoformat(closing) + timedelta(days=round(365.2425 * (2027-fy0)))
    def unpack(field):
        return field.get("raw") if isinstance(field,dict) else field
    candidates = []
    for item in trends or []:
        if not isinstance(item,dict) or item.get("period") not in ("0y","+1y"):
            continue
        try:
            end = datetime.strptime(str(item["endDate"]),"%Y-%m-%d")
        except (KeyError,ValueError,TypeError):
            continue
        if abs((end-target).days)>35:
            continue
        est = item.get("earningsEstimate")
        if not isinstance(est,dict) or est.get("earningsCurrency")!="USD":
            continue
        avg = number56(unpack(est.get("avg")))
        n = number56(unpack(est.get("numberOfAnalysts")))
        if avg is None or n is None or not 1<=n<=10000 or not n.is_integer():
            continue
        candidates.append({"avg":avg,"n":int(n),"ending":end.strftime("%Y-%m")})
    return candidates[0] if len(candidates)==1 else None



# V5.12. Saved values are a dated recovery copy, never interpreted as live data.
# Last US close, TTM EPS, book value per share, 52-week high if verified,
# FY2027 estimate, analyst count, period end, estimate 90 days earlier, FY26->27 change.
SAVED_DAY59 = "2026-12-16"
SAVED59 = {
 'MS': (167.63, 12.61, 68.591, 232.25, 13.62558, 22, '2027-12', 13.68021, 5.78),
 'DELL': (349.625, 23.72, -0.718, 595.51, 29.86781, 27, '2027-01', 25.91481, None),
 'AAPL': (326.57, 8.98, 7.713, 360.83, 9.43394, 40, '2027-09', 9.59571, None),
 'ABBV': (284.5, 5.82, -2.593, 302.98, 16.23469, 29, '2027-12', 16.26754, 16.07),
 'AMAT': (304.9, 12.62, 33.046, 739.67, 19.40198, 36, '2027-10', 18.52857, None),
 'AMD': (454.45, 4.68, 41.701, 658.52, 17.64064, 49, '2027-12', 15.57069, 118.19),
 'AMGN': (466.91, 17.25, 26.534, 488.53, 25.18052, 34, '2027-12', 24.4023, 6.9),
 'AMZN': (250.29, 12.57, 56.757, 287.2, 10.69057, 59, '2027-12', 10.50859, -16.45),
 'ANET': (204.11, 3.73, 13.018, 217.41, 6.06573, 30, '2027-12', 5.16028, 38.6),
 'AVGO': (360.68, 9.36, 23.538, 495.0, 30.68706, 49, '2027-10', 30.29366, 55.27),
 'BAC': (44.78, 4.19, 39.255, 65.23, 5.08537, 17, '2027-12', 5.27888, 16.53),
 'BRK-B': (558.17, 35.73, None, 596.92, 22.81662, 3, '2027-12', 22.19254, 0.4),
 'CAT': (544.63, 25.48, 46.948, 1073.46, 32.14023, 27, '2027-12', 32.37734, 18.8),
 'COST': (1013.51, 21.92, 53.776, 1123.67, 22.85202, 33, '2027-08', 22.66559, None),
 'CRWD': (235.13, 0.12, 5.737, 286.99, 1.28336, 49, '2027-01', 1.25621, None),
 'CSCO': (120.15, 3.76, 13.115, 130.37, 5.47566, 29, '2027-07', 5.14263, None),
 'CVX': (192.81, 13.62, 99.591, 236.48, 16.2529, 27, '2027-12', 13.56267, -11.03),
 'DIS': (126.24, 5.63, 64.323, 134.39, 7.62373, 27, '2027-09', 7.48264, None),
 'GE': (320.2, 8.75, 16.956, 388.84, 9.97605, 13, '2027-12', 9.74578, 22.39),
 'GOOGL': (266.0, 19.15, 53.646, 408.61, 14.88879, 53, '2027-12', 14.89817, -23.78),
 'GS': (792.94, 69.55, 366.927, 1153.99, 74.50345, 24, '2027-12', 73.76336, 4.26),
 'HD': (328.54, 14.25, 18.17, 397.63, 15.66498, 34, '2028-01', 16.0248, 4.61),
 'IBM': (267.77, 11.72, 37.6, 332.46, 13.25881, 25, '2027-12', 13.16241, 6.83),
 'INTC': (53.65, -2.35, 21.641, 142.35, 1.79401, 45, '2027-12', 2.04479, 20.75),
 'JNJ': (253.5, 6.59, 33.87, 290.25, 11.25075, 23, '2027-12', 12.285, 6.2),
 'JPM': (292.01, 23.84, 132.297, 366.5, 25.6414, 15, '2027-12', 24.93782, 7.42),
 'KO': (93.14, 3.41, 8.687, 100.56, 3.53219, 26, '2027-12', 3.52638, 5.47),
 'LIN': (487.91, 15.06, 85.871, 548.2, 18.29749, 10, '2027-12', 18.25571, 2.17),
 'LLY': (1331.11, 30.81, 45.187, 1475.25, 51.1055, 29, '2027-12', 47.31582, 43.46),
 'LRCX': (184.87, 6.71, 11.134, 438.5, 9.65622, 31, '2027-06', 9.46911, None),
 'LULU': (90.495, 11.31, 43.211, 225.98, 7.17392, 26, '2028-01', 8.74688, -25.66),
 'MA': (642.64, 19.11, 7.743, 682.16, 23.18772, 42, '2027-12', 23.02481, 15.63),
 'MCD': (279.0, 12.64, -0.486, 341.75, 13.64069, 32, '2027-12', 13.9782, 5.4),
 'META': (677.91, 29.31, 106.567, 779.82, 33.70931, 57, '2027-12', 33.83572, 16.27),
 'MRK': (134.27, 1.0, 18.199, 156.92, 8.89556, 26, '2027-12', 9.55054, 218.87),
 'MSFT': (422.29, 19.16, 63.351, 559.15, 20.08393, 33, '2027-06', 19.75972, None),
 'MU': (801.79, 74.33, 122.35, 1255.0, 175.04932, 37, '2027-08', 156.79967, None),
 'NFLX': (59.6, 3.46, 7.132, 108.95, 3.75648, 46, '2027-12', 3.81626, 4.8),
 'NKE': (33.59, 2.08, 10.263, 68.49, 1.24995, 38, '2027-05', 1.70317, None),
 'NVDA': (123.28, 9.31, 11.082, 243.37, 9.64922, 53, '2027-01', 9.30687, None),
 'ORCL': (112.42, 5.86, 24.301, 250.25, 8.20074, 38, '2027-05', 8.1414, None),
 'PANW': (455.27, 0.57, 35.0, 481.24, 4.28006, 53, '2027-07', 4.184, None),
 'PEP': (136.1, 7.95, 16.343, 171.48, 8.58613, 24, '2027-12', 8.97539, 2.24),
 'PG': (172.78, 6.61, 23.449, 178.24, 6.9973, 21, '2027-06', 6.97974, None),
 'PLTR': (182.96, 1.49, 4.661, 212.94, 2.56615, 34, '2027-12', 2.32299, 50.35),
 'PM': (177.11, 6.85, -5.092, 214.35, 9.00447, 17, '2027-12', 9.1547, 7.9),
 'RTX': (196.61, 6.15, 51.318, 226.88, 8.09477, 25, '2027-12', 7.85586, 4.81),
 'TMO': (698.45, 18.96, 147.797, 727.56, 27.79191, 29, '2027-12', 27.53117, 9.95),
 'TSLA': (363.56, 0.9, 22.588, 498.83, 2.16833, 33, '2027-12', 2.29264, 25.3),
 'TXN': (273.26, 7.71, 20.99, 334.03, 11.59656, 27, '2027-12', 10.1005, 28.04),
 'UNH': (338.88, 17.52, 109.482, 461.62, 23.46949, 23, '2027-12', 22.61096, 13.83),
 'V': (418.96, 12.32, 19.167, 442.23, 15.03028, 40, '2027-09', 15.0043, None),
 'WFC': (74.24, 7.13, 52.858, 97.76, 8.06352, 22, '2027-12', 7.96309, 9.95),
 'WMT': (119.43, 2.76, 12.369, 135.16, 2.88962, 42, '2027-01', 2.88661, None),
 'XOM': (146.9, 9.42, 65.157, 188.5, 12.19806, 25, '2027-12', 10.75521, -9.84)}

# Yahoo Finance US session reference, independent of the EPS snapshot.
PRICE_DAY511="2026-12-17"
PRICES511={'NKE': [33.745, 68.49],
 'LULU': [91.105, 225.98],
 'PEP': [136.295, 171.48],
 'ANET': [217.43, 217.9],
 'MCD': [278.59, 341.75],
 'ORCL': [120.42, 250.25],
 'WFC': [76.705, 97.76],
 'LRCX': [197.77, 438.5],
 'DIS': [126.34, 134.39],
 'LIN': [490.725, 548.2],
 'GS': [815.61, 1153.99],
 'AMAT': [323.79, 739.67],
 'CRWD': [240.84, 286.99],
 'TXN': [287.745, 334.03],
 'NFLX': [60.535, 108.95],
 'CAT': [567.535, 1073.46],
 'IBM': [271.16, 332.46],
 'TMO': [707.42, 727.56],
 'INTC': [57.79, 142.35],
 'AMGN': [469.45, 488.53],
 'RTX': [195.5, 226.88],
 'PM': [178.795, 214.35],
 'BAC': [46.02, 65.23],
 'UNH': [345.39, 461.62],
 'MRK': [136.985, 156.92],
 'HD': [327.56, 397.63],
 'GE': [329.1, 388.84],
 'PANW': [460.425, 481.24],
 'CVX': [197.09, 236.48],
 'KO': [92.85, 100.56],
 'PG': [171.72, 178.24],
 'COST': [1015.92, 1123.67],
 'ABBV': [283.14, 302.98],
 'CSCO': [125.395, 130.37],
 'WMT': [119.24, 135.16],
 'MA': [644.77, 682.16],
 'XOM': [149.98, 188.5],
 'JNJ': [251.67, 290.25],
 'MS': [167.63, 232.25],
 'DELL': [349.72, 595.51],
 'AMD': [499.42, 658.52],
 'V': [421.845, 442.23],
 'JPM': [300.45, 366.5],
 'MU': [834.73, 1255.0],
 'BRK-B': [563.44, 596.92],
 'TSLA': [373.45, 498.83],
 'LLY': [1323.2, 1475.25],
 'META': [703.82, 779.82],
 'AVGO': [384.17, 495.0],
 'AMZN': [259.025, 287.2],
 'GOOGL': [279.52, 408.61],
 'NVDA': [137.742, 243.37],
 'MSFT': [439.42, 559.15],
 'AAPL': [328.83, 360.83],
 'PLTR': [193.76, 212.94]}


def age59(day):
    try:
        return (pd.Timestamp.now(tz="America/New_York").date()-datetime.fromisoformat(day).date()).days
    except (TypeError, ValueError):
        return 10000


def raw59(x):
    return number56(x.get("raw") if isinstance(x,dict) else x)


def positive59(x):
    n=raw59(x)
    return n if n is not None and n>0 else None


def day59(stamp):
    try:
        return pd.to_datetime(positive59(stamp),unit="s",utc=True).tz_convert("America/New_York").date().isoformat()
    except Exception:
        return ""


def annual_estimate59(symbol,rows):
    if symbol not in FY27_ANCHORS or not isinstance(rows,list):
        return None
    try:
        result=estimate58(symbol,rows)
        if not result:
            return None
        match=next(r for r in rows if r.get("period") in ("0y","+1y") and str(r.get("endDate",""))[:7]==result["ending"])
        trend=match.get("epsTrend") or {}
        old=positive59(trend.get("90daysAgo")) if trend.get("epsTrendCurrency","USD")=="USD" else None
        result.update(old=old,change=None)
        if match["period"]=="+1y":
            prior=next((r for r in rows if r.get("period")=="0y"),{})
            e=prior.get("earningsEstimate") or {}
            base=positive59(e.get("avg"))
            if base and e.get("earningsCurrency")=="USD" and 330<=(datetime.fromisoformat(match["endDate"])-datetime.fromisoformat(prior["endDate"])).days<=380:
                result["change"]=round(100*(result["avg"]/base-1),2)
        return result
    except (AttributeError,TypeError,ValueError,KeyError,StopIteration):
        return None


def analysis_page59(symbol):
    # Use only the selected symbol's structured, dated USD data in the public analysis page.
    if not re.fullmatch(r"[A-Z0-9.-]{1,12}",symbol):
        return {},None
    try:
        url=f"https://finance.yahoo.com/quote/{symbol}/analysis/"
        req=Request(url,headers={"User-Agent":"StockBuyTimer/5.9 (public company analysis)","Accept":"text/html"})
        with urlopen(req,timeout=5) as response:
            html=response.read(3500000).decode("utf-8",errors="replace")
        for tag,content in re.findall(r"<script\b([^>]*)>(.*?)</script>",html,re.S|re.I):
            if "application/json" not in tag or f"/quoteSummary/{symbol}?" not in tag:
                continue
            try:
                payload=json.loads(json.loads(content)["body"])["quoteSummary"]["result"][0]
                quote=payload["price"]
                if quote.get("symbol")!=symbol or quote.get("currency")!="USD":
                    continue
                stamp=day59(quote.get("regularMarketTime"))
                if not 0<=age59(stamp)<=7:
                    continue
                summary=payload.get("summaryDetail") or {}
                estimate=annual_estimate59(symbol,(payload.get("earningsTrend") or {}).get("trend"))
                return dict(price=positive59(quote.get("regularMarketPrice")),day=stamp,
                            pe=positive59(summary.get("trailingPE")),high=positive59(summary.get("fiftyTwoWeekHigh"))),estimate
            except (TypeError,KeyError,ValueError,IndexError,AttributeError):
                continue
    except Exception:
        pass
    return {},None


def price_history59(ticker):
    try:
        f=ticker.history(period="1y",auto_adjust=False,actions=True,timeout=6)
        f=f.dropna(subset=["Close"]).sort_index()
        end=f.index[-1]
        day=end.date().isoformat()
        f=f[f.index>end-timedelta(weeks=52)]
        splits=f.index[f["Stock Splits"]>0] if "Stock Splits" in f else []
        return dict(price=positive59(f.Close.iloc[-1]),day=day,
                    high=positive59(f.High.max()) if f.High.count()>=210 else None,
                    split=splits[-1].date().isoformat() if len(splits) else "")
    except Exception:
        return {}


def book59(ticker):
    try:
        f=get_statement56(ticker,"quarterly_balance_sheet")
        dt=max(f.columns)
        if not 0<=age59(dt.date().isoformat())<=180:
            return None
        equity=row56(f,dt,"Common Stock Equity")
        shares=positive59(row56(f,dt,"Ordinary Shares Number"))
        if equity is not None and shares:
            return equity/shares
    except Exception:
        pass
    return None


# Refresh the per-ticker fallback whenever a complete quote is available.
# Only numeric company data is written, no user selections or credentials.
def last_good59(symbol):
    baseline=(PRICE_DAY511 if symbol in ("DELL","MS") else SAVED_DAY59,SAVED59.get(symbol))
    if not re.fullmatch(r"[A-Z0-9-]{1,12}",symbol):
        return baseline
    path=SNAPSHOT_PATH.parent / f"quote59_{symbol}.json"
    try:
        item=json.loads(path.read_text(encoding="utf-8"))
        day=item["day"]
        fields=item["values"]
        if (item["symbol"]==symbol and 0<=age59(day)<=7 and day>=baseline[0]
            and len(fields)==9 and all(raw59(fields[i]) is not None for i in (0,1,3,4,5,7))
            and all(v is None or isinstance(v,(int,float)) for i,v in enumerate(fields) if i!=6)
            and re.fullmatch(r"[0-9]{4}-[0-9]{2}",fields[6])):
            return day,fields
    except (OSError,ValueError,KeyError,TypeError,IndexError):
        pass
    return baseline


def remember59(symbol,q):
    f=q["forecast"]
    if (not re.fullmatch(r"[A-Z0-9-]{1,12}",symbol) or not f or not f.get("old")
        or not q["price"] or not q["high"] or q["eps"] is None
        or any("저장" in flag for flag in q["flags"])):
        return
    try:
        day,old=last_good59(symbol)
        if old and day>q["when"]:
            return
        values=[q["price"],q["eps"],q["book"],q["high"],f["avg"],f["n"],f["ending"],f["old"],f["change"]]
        persist_snapshot(SNAPSHOT_PATH.parent / f"quote59_{symbol}.json",
                         {"symbol":symbol,"day":q["when"],"values":values})
    except (OSError,TypeError,ValueError):
        pass


def resolve59(symbol,info,forecast,web,web_est,hist,book):
    flags=[]
    saved_day,saved=last_good59(symbol)
    if not 0<=age59(saved_day)<=7:
        saved=None
    qday=day59(info.get("regularMarketTime"))
    p=positive59(info.get("regularMarketPrice")) or positive59(info.get("currentPrice"))
    if not 0<=age59(qday)<=7 or info.get("currency","USD")!="USD":
        p=None
    split=day59(info.get("lastSplitDate")) or hist.get("split","")
    if split and split>saved_day:
        saved=None
    candidates=[(d,v,k,h) for d,v,k,h in [
        (qday,p,"시세",positive59(info.get("fiftyTwoWeekHigh"))),
        (web.get("day"),web.get("price"),"분석 페이지",web.get("high")),
        (hist.get("day"),hist.get("price"),"일봉",hist.get("high"))]
        if v and 0<=age59(d)<=7]
    if saved:
        candidates.append((saved_day,saved[0],"저장 시세",saved[3]))
    if symbol in PRICES511 and 0<=age59(PRICE_DAY511)<=7 and (not split or split<=PRICE_DAY511) and (not saved or saved_day<PRICE_DAY511):
        last,peak=PRICES511[symbol]
        candidates.append((PRICE_DAY511,last,"저장 시세",peak))
    if candidates:
        day,price,source,_=max(candidates,key=lambda row:row[0])
        high=next((h for d,v,k,h in candidates if d==day and h and h>=price*.9999),None)
        if source!="시세":
            flags.append(source)
    else:
        day,price,high="",None,None
    eps=raw59(info.get("trailingEps")) if info.get("financialCurrency","USD")=="USD" else None
    # Never combine a P/E with a price from a different snapshot.
    if eps is None:
        for same_price,same_pe in [(p,positive59(info.get("trailingPE"))),(web.get("price"),web.get("pe"))]:
            if same_price and same_pe:
                eps=round(same_price/same_pe,4)
                flags.append("동일 시점 주가와 PER로 EPS 역산")
                break
    if eps is None and saved and saved[1] is not None:
        eps=saved[1]
        flags.append("저장 EPS")
    if book is None and saved and saved[2] is not None:
        book=saved[2]
        flags.append("저장 주당순자산")
    if symbol=="BRK-B":
        # Data providers may pair B shares with class A book value.
        book=None
        flags.append("종류주 기준이 다른 PBR 제외")
    if book is not None and book<=0:
        flags.append("순자산이 0 이하라 PBR 제외")
    if eps is not None and eps<=0:
        flags.append("EPS가 0 이하라 PER 제외")
    if not forecast or (forecast.get("old") is None and web_est and web_est.get("old")):
        forecast=web_est or forecast
    if not forecast and saved and saved[4] is not None:
        forecast=dict(avg=saved[4],n=saved[5],ending=saved[6],old=saved[7],change=saved[8],saved=saved_day)
        flags.append("저장 추정치")
    if any("저장" in flag and flag!="저장 시세" for flag in flags):
        flags.append(f"저장 재무·전망 기준일 {saved_day} (미국)")
    return dict(when=day,price=price,eps=eps,pe=price/eps if price and eps and eps>0 else None,
                pbr=price/book if price and book and book>0 else None,high=high,split=split,
                forecast=forecast,flags=flags,book=book)


def fetch59(symbol):
    ticker=yf.Ticker(symbol)
    try:
        info=ticker.info or {}
        if not isinstance(info,dict) or info.get("symbol",symbol)!=symbol:
            info={}
    except Exception:
        info={}
    if info.get("currency","USD")!="USD" or (info.get("regularMarketTime") and not 0<=age59(day59(info["regularMarketTime"]))<=7):
        info={}
    forecast=None
    if symbol in FY27_ANCHORS:
        try:
            _=ticker.earnings_estimate
            forecast=annual_estimate59(symbol,getattr(getattr(ticker,"_analysis",None),"_earnings_trend",None))
        except Exception:
            pass
    web,web_est={},None
    if (symbol in FY27_ANCHORS and (not forecast or not forecast.get("old"))) or raw59(info.get("trailingEps")) is None or not info.get("regularMarketTime"):
        web,web_est=analysis_page59(symbol)
    hist={}
    if not ((info.get("regularMarketTime") and positive59(info.get("regularMarketPrice")) and positive59(info.get("fiftyTwoWeekHigh"))) or (web.get("price") and web.get("high"))):
        hist=price_history59(ticker)
    book=raw59(info.get("bookValue"))
    if book is None and symbol!="BRK-B":
        pb=positive59(info.get("priceToBook"))
        price=positive59(info.get("regularMarketPrice"))
        book=price/pb if price and pb else book59(ticker)
    result=resolve59(symbol,info,forecast,web,web_est,hist,book)
    remember59(symbol,result)
    result["industry"]=str(info.get("industry",""))
    return result


class Incomplete59(Exception):
    pass


@st.cache_data(ttl=1800,show_spinner=False,max_entries=90)
def good_quote59(symbol):
    q=fetch59(symbol)
    if (not q["price"] or q["eps"] is None or not q["high"] or not q["forecast"] or not q["forecast"].get("old")
        or (q["book"] is None and symbol!="BRK-B") or any("저장" in s for s in q["flags"])):
        raise Incomplete59(q)
    return q


@st.cache_data(ttl=180,show_spinner=False,max_entries=90)
def quote59(symbol):
    try:
        return good_quote59(symbol)
    except Incomplete59 as partial:
        return partial.args[0]



def score59(data,report):
    """Drawdown screen, not a fair-value model. Missing data never raises a score."""
    high=positive59(data.get("high"))
    price=positive59(data.get("price"))
    eps=number56(data.get("eps"))
    fc=data.get("forecast") or {}
    old=positive59(fc.get("old"))
    avg=number56(fc.get("avg"))
    peak=max(report[4]) if report and len(report[4])==3 else None
    drop=round(100*(price/high-1),8) if price and high and high>=price*.9999 else None
    strength=round(100*(eps/peak-1),8) if peak and peak>0 and eps is not None else None
    revision=round(100*(avg/old-1),8) if old and avg is not None else None
    def points(v,limit):
        return round(max(0,min(1,v))*limit)
    parts=[
        ("52주 고점 대비",drop,points(-drop/30,40) if drop is not None else None,40),
        ("3년 최고 대비 현재 EPS",strength,points(1+strength/30,35) if strength is not None else None,35),
        ("FY27 전망 · 90일 변화",revision,points((revision+10)/15,25) if revision is not None else None,25)]
    reasons=[]
    cautions=[]
    if not 0<=age59(data.get("when"))<=7 or drop is None:
        reasons.append("최근 주가와 52주 고점 확인 필요")
    if not report or not 0<=age59(report[2])<=430:
        reasons.append("최근 연간 공시 확인 필요")
    if report and report[3]>=2027:
        reasons.append("FY2027 공시 완료 · 다음 추정 연도 설정 필요")
    if report and data.get("split") and data["split"]>report[2]:
        reasons.append("공시 후 주식분할로 EPS 단위 확인 필요")
        parts[1]=(parts[1][0],None,None,35)
    elif eps is not None and eps<=0:
        reasons.append("최근 12개월 EPS가 0 이하")
    elif strength is None:
        reasons.append("비교 가능한 EPS 부족")
    elif strength<=-20:
        reasons.append("최근 EPS가 3년 최고치보다 20% 이상 낮음")
    if avg is not None and avg<=0:
        reasons.append("FY2027 예상 EPS가 0 이하")
    elif revision is None:
        reasons.append("FY2027 추정치 또는 90일 전 자료 부족")
    elif revision<=-10:
        reasons.append("90일간 EPS 전망이 10% 이상 하락")
    if fc.get("n",0)<3 and avg is not None:
        reasons.append("추정 참여자 3명 미만")
    if fc.get("change") is not None and fc["change"]<=-10:
        cautions.append(f'FY2027 예상 EPS가 FY2026 예상치보다 {abs(fc["change"]):.1f}% 낮아요. 이익 감소의 원인을 확인하세요.')
    if reasons:
        return None,"평가 보류"," · ".join(reasons),parts,cautions
    total=sum(r[2] for r in parts)
    if drop>-15:
        label,why="낙폭 작음","52주 고점에서 아직 15% 미만 하락했어요."
    elif total>=75:
        label,why="우선 검토","고점에서 15% 이상 하락했고, 이익과 전망은 비교적 안정적이에요."
    else:
        label,why="관찰 중","주가가 내린 폭과 이익 변화를 함께 확인하세요."
    if cautions and label=="우선 검토":
        label,why="이익 전망 확인","최근 전망은 비교적 안정적이지만 내년 예상 이익은 줄었어요."
    return total,label,why,parts,cautions


SCORE_STYLE59="""
<style>
.f56 .score59{border:1px solid var(--rule);border-radius:16px;padding:17px 19px;background:linear-gradient(100deg,rgba(21,174,153,.075),var(--tile))}
.f56 .score59.hold{background:linear-gradient(100deg,rgba(210,152,56,.09),var(--tile))}
.score59 .tag59{font-size:12px;font-weight:650;border-radius:6px;padding:4px 9px;background:rgba(19,182,156,.13)}
.score59.hold .tag59{background:rgba(220,162,70,.17)}
.score59 .tally59{font-size:27px;letter-spacing:-1px;font-weight:750;line-height:1.1}
.score59 .tally59 small{font-size:14px;letter-spacing:0;color:var(--soft)}
.score59 .summary59{font-size:14px;margin-top:10px}
.score59 .parts59{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px;margin-top:16px}
.score59 .value59{font-size:18px;font-weight:700}
.score59 .rail59{height:5px;border-radius:5px;background:rgba(130,149,165,.20);margin-top:7px;overflow:hidden}
.score59 .rail59 div{height:100%;border-radius:5px}
.score59 .note59{font-size:13px;border-left:3px solid #d59b43;padding-left:10px;margin-top:12px}
@container(max-width:640px){
.score59 .parts59{grid-template-columns:1fr;gap:11px;margin-top:13px}
.score59 .item59{display:grid;align-items:center;gap:2px 7px;grid-template-columns:1fr auto}
.score59 .rail59{grid-column:1/-1;margin-top:1px}
.score59 .value59{font-size:15px}
.score59 .item59 .band{gap:8px}
.f56 .score59{padding:13px}
.score59 .summary59{font-size:13px}
.score59 .tally59{font-size:23px}
.score59 .tag59{padding:3px 6px}
}
@container(max-width:350px){
.score59 .item59{grid-template-columns:1fr}
.score59 .label{font-size:12px}
}
</style>
"""


def render_score59(data,report):
    total,label,why,parts,cautions=score59(data,report)
    boxes=[]
    for (name,val,pts,limit),color in zip(parts,["#23b4a1","#739ee5","#a58bea"]):
        value="—" if val is None else f"{val:+.1f}%"
        credit="—" if pts is None else str(pts)
        width=100*(pts or 0)/limit
        boxes.append(f'<div class="item59"><span class="sub">{name}</span>'
          f'<div class="band"><span class="value59">{value}</span><span class="sub">{credit}/{limit}점</span></div>'
          f'<div class="rail59"><div style="width:{width:.2f}%;background:{color}"></div></div></div>')
    tally=f'<span class="tally59">{total}<small> / 100</small></span>' if total is not None else ""
    warnings="".join(f'<div class="note59">{escape(text)}</div>' for text in cautions)
    state="hold" if total is None or cautions else ""
    st.html(SCORE_STYLE59+f"""<div class="f56"><div class="score59 {state}">
    <div class="band"><span class="head">종합 매력도 <span class="sub">· 낙폭 중심</span></span>
    <div class="band"><span class="tag59">{label}</span>{tally}</div></div>
    <div class="summary59">{escape(why)}</div>
    <div class="parts59">{''.join(boxes)}</div>{warnings}</div></div>""")
    with st.expander("점수와 평가 보류 기준"):
        st.markdown("""**장기투자 후보를 살펴보는 순서**를 정하기 위한 시범 기준입니다. 적정가나 반등 확률을 뜻하지 않습니다.

- **낙폭 40점** · 52주 장중 최고가에서 30% 하락할 때까지 비례해서 올라갑니다. 더 하락해도 40점입니다.
- **이익 유지 35점** · 최근 12개월 EPS가 최근 3개 회계연도 중 최고 EPS 이상이면 만점입니다. 최고치보다 30% 낮으면 0점입니다.
- **전망 변화 25점** · 같은 FY2027의 평균 EPS 전망을 90일 전과 비교합니다. 10% 하향 시 0점, 5% 이상 상향 시 만점입니다. 세 항목 모두 구간 안에서 비례 배점하고 반올림합니다.
- **평가 보류** · 최근 EPS가 최고치보다 20% 이상 낮거나 전망이 10% 이상 하향되면 합계를 표시하지 않습니다. 최근 또는 예상 EPS가 0 이하이거나 추정 참여자가 3명 미만인 경우, 기준일이나 자료가 불충분한 경우도 보류합니다.
- **우선 검토** · 15% 이상 하락하고 총점이 75점 이상이면 표시합니다. FY2026과 FY2027 추정치가 함께 있을 때 다음 해 예상 EPS가 10% 이상 감소하면 ‘이익 전망 확인’을 먼저 표시합니다.

일회성 이익, 사업 경쟁력, 적정 PER, 은행의 대손 비용 등은 점수에 포함되지 않습니다. 실적과 추정치의 회계 기준도 다를 수 있어요.""")


def eps_panel57(ticker, report, status, forecast=None):
    if not report:
        return '<div class="f56"><div class="head">연간 EPS</div><div class="sub">3개년 연간 공시를 확인하지 못했습니다.</div></div>'
    cik,acc,day,fy,values=report
    link=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-','')}/{acc}-index.html"
    title=SPECIAL57.get(ticker,"희석 EPS")
    desc="주당 달러 · 실적은 전년 대비"
    show_est = fy<2027
    avg=forecast["avg"] if show_est and forecast is not None else None
    combined=list(values)+([avg] if avg is not None else [])
    blocks=[]
    low,high=min(0,*combined),max(0,*combined)
    span=high-low or 1
    zero=-100*low/span
    def track(value,color):
        if value is None:
            return '<div class="etrack"></div>'
        start=zero+min(value,0)/span*100
        fill=abs(value)/span*100
        return (f'<div class="etrack"><div style="left:{start:.3f}%;width:{fill:.3f}%;background:{color}"></div>'
                f'<i style="left:{zero:.3f}%"></i></div>')
    def dollars(value):
        if value is None:
            return "—"
        return ("−" if value<0 else "")+f"${abs(value):,.2f}"
    for i,value in enumerate(values):
        delta,tone=eps_delta57(value,values[i-1] if i else None)
        color=("#27bfa9" if i==2 else "#669cad") if value>=0 else "#df946b"
        blocks.append(f'<div class="ecell"><span class="sub">FY{fy-2+i}</span><b>{dollars(value)}</b>{track(value,color)}'
                      f'<span class="trend {tone}">{delta}</span></div>')
    note=f' · {escape(status)}' if status else ""
    extra=""
    if show_est:
        label=f'{forecast["n"]}명 평균' if avg is not None else '자료 없음'
        ending=f' · {forecast["ending"]} 결산 예상' if avg is not None else ''
        if forecast and forecast.get("saved"):
            ending+=f" · 저장 {forecast['saved']}" 
        blocks.append(f'<div class="ecell estimate58"><span class="sub">FY2027(E)</span><b>{dollars(avg)}</b>'
                      f'{track(avg,"#a593ec")}<span class="trend">{label}</span></div>')
        extra=(f'<div class="esource"><a href="https://finance.yahoo.com/quote/{escape(ticker)}/analysis/" target="_blank" rel="noopener noreferrer">'
               f'Yahoo Finance 추정치 ↗</a>{ending} · 공시 EPS와 산정 기준이 다를 수 있습니다.</div>')
    css="estrip with-estimate" if show_est else "estrip"
    return (f'<div class="f56"><div class="band"><div class="head">연간 {title}</div><span class="sub">{desc}</span></div>'
            +f'<div class="{css}">'+"".join(blocks)+'</div>'
            +f'<div class="esource"><a href="{link}" target="_blank" rel="noopener noreferrer">SEC 10-K 원문 ↗</a> · {day} 제출{note}</div>'
            +extra+'</div>')


def peer_line57(ticker):
    tickers=PEERS57.get(ticker,"").split()
    if not tickers:
        return
    chips="".join(f'<span class="peertag">{escape(t)}</span>' for t in tickers if t!=ticker)
    st.html(f'<div class="f56"><div class="peerline"><span class="sub">주요 경쟁사</span>{chips}</div></div>')



# V5.12 · A single responsive list for screening, saved companies and dividends.
BOARD_STYLE = """
:host{display:block}
*{box-sizing:border-box}
#board{container-type:inline-size;--ink:var(--st-text-color,inherit);color:var(--ink);font-family:inherit;font-variant-numeric:tabular-nums;--soft:color-mix(in srgb,currentColor 67%,transparent);--rule:color-mix(in srgb,currentColor 13%,transparent);--light:color-mix(in srgb,currentColor 3%,transparent);--accent:#159a8b;--gold:#c38622;line-height:1.4}
button,select,input{font:inherit;color:inherit;box-sizing:border-box}
button{border:none;cursor:pointer;background:none;padding:0}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid #20b6a2;outline-offset:-2px}
.toolbar{display:flex;align-items:center;gap:10px;margin-bottom:13px}
.search,select{background:var(--light);border:1px solid var(--rule);border-radius:10px;height:42px;font-size:14px;padding:0 12px;min-width:0}
.search{flex:1;display:flex;align-items:center;gap:9px}
.search svg{width:17px;flex-shrink:0}
.search input{width:100%;background:none;border:0;min-width:0;padding:5px}
.deck{grid-template-columns:repeat(auto-fill,minmax(min(290px,100%),1fr))!important}
select option{background:var(--st-background-color,Canvas);color:var(--st-text-color,CanvasText)}
.tools,.foot{font-size:12px;color:var(--soft);margin:8px 1px;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.shell{border:1px solid var(--rule);border-radius:15px;overflow:hidden}
.item,.hdr{display:flex;align-items:center;position:relative}
.item{border-top:1px solid var(--rule)}
.item:first-child{border:0}
.hdr{background:var(--light);font-size:12px;color:var(--soft);font-weight:600}
.item:hover,.item:focus-within{background:rgba(24,178,159,.075)}
.grid{display:grid;align-items:center;width:100%;min-width:0;gap:10px;text-align:right;padding:12px 15px 12px 8px;grid-template-columns:30px minmax(125px,1.6fr) 1fr 1fr 1fr 1.05fr minmax(95px,1fr) 14px}
.hdr .grid{padding-block:10px}
.item .grid{font-size:14px;font-weight:520;min-height:65px}
.grid span{min-width:0}.grid .name{text-align:left;overflow:hidden}
.name b,.name small,.name em{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.name b{font-size:15px;font-weight:720;letter-spacing:.1px}
.name small{font-size:12px;color:var(--soft);font-weight:420;margin-top:2px}
.rank{font-size:12px;text-align:center;color:var(--soft)}
.fav,.spacer{width:42px;flex-shrink:0;text-align:center}
.fav{height:44px;display:grid;place-items:center;color:var(--soft);opacity:.7}
.fav svg{width:19px;height:19px}.fav.on,.fav:hover{color:#dfa72b;opacity:1}
.fav.on svg{fill:currentColor}
.metric{font-size:16px;font-weight:720}
.meter{display:block;height:4px;border-radius:9px;background:var(--rule);margin:4px 0 0 auto;max-width:80px;overflow:hidden}
.meter i{display:block;height:100%;background:#26b9a3;border-radius:8px}
.pill{font-size:12px;line-height:1.6;font-weight:600;white-space:nowrap;justify-self:end;padding:4px 9px;border-radius:7px;background:var(--light)}
.good{background:rgba(26,183,158,.14);color:color-mix(in srgb,#18b59c 65%,var(--st-text-color,#555))}
.warn{background:rgba(218,151,55,.13);color:color-mix(in srgb,#d3952d 70%,var(--st-text-color,#555))}
.muted{color:var(--soft)}
.arrow{color:var(--soft);font-size:21px;font-weight:400;text-align:center}
.hide{display:none!important}
.empty{text-align:center;padding:32px 8px;word-break:keep-all;font-size:14px}
.deck{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:12px}
.deck .item{display:block;border:1px solid var(--rule);border-radius:14px;overflow:hidden}
.deck .fav{position:absolute;z-index:1;right:7px;top:6px}
.card{width:100%;display:block;text-align:left;padding:18px}
.card .name{display:block;max-width:80%;margin-bottom:17px}.card .name b{font-size:19px}
.brief{display:flex;align-items:center;justify-content:space-between;gap:12px}
.brief b{font-size:22px}.brief .meter{max-width:none;margin:9px 0 15px}
.pair{display:flex;justify-content:space-between;font-size:13px;margin:6px 0;gap:10px}
.pair span:first-child{color:var(--soft)}.pair strong{font-weight:650}
.card .why{border-top:1px solid var(--rule);padding-top:12px;margin-top:12px;font-size:13px;word-break:keep-all;display:block}
.div .grid{grid-template-columns:32px minmax(130px,1.6fr) 1fr 1fr 1fr 1.25fr 14px}
.div .spacer{width:8px}
@container(max-width:840px){
.grid{grid-template-columns:26px minmax(96px,1.4fr) 1fr 1fr 1fr 1.1fr 10px;gap:7px;padding-right:10px}
.estimate{display:none}
.div .grid{grid-template-columns:25px minmax(90px,1.5fr) 1fr 1fr 1fr 1.3fr 10px}
.fav,.spacer{width:36px}
}
@container(max-width:630px){
.grid,.div .grid{grid-template-columns:23px minmax(70px,1.35fr) 1fr 1fr 9px;padding:10px 8px 10px 0;gap:6px}
.price,.decision,.div .average,.div .income{display:none}
.div .grid{padding-left:7px}.div .spacer{width:0}
.grid .name em{display:block!important;font-style:normal;font-size:11px;color:var(--soft);white-space:normal}
.grid .name small{margin-top:0;font-size:11px}
.item .grid,.search,select{font-size:13px}
.pill{padding:2px 5px;font-size:11px}.tools,.foot{font-size:11px;gap:4px}
.name b,.metric{font-size:14px}.hdr,.rank{font-size:11px}
.search,select{padding:0 7px}.search{gap:3px}.toolbar{gap:6px}
.fav,.spacer{width:33px}.fav svg{width:17px}
.meter{max-width:56px}.arrow{font-size:18px}
}
@container(max-width:350px){
.grid,.div .grid{gap:4px;grid-template-columns:19px minmax(61px,1.25fr) 1fr .95fr 7px}
.search svg{display:none}.search input{font-size:12px}.item .grid{font-size:12px}
.fav,.spacer{width:29px}.hdr .grid{font-size:10px}
}
"""
BOARD_JS = r"""
export default function({parentElement, data, setTriggerValue}) {
 const root=parentElement.querySelector('#board');
 const {rows,mode}=data;
 const div=mode==='div',watch=mode==='watch',single=mode==='one';
 const savedKey='stock-buy-timer.favorites.1', viewKey='stock-buy-timer.view.'+mode;
 const get=(store,key,fallback)=>{try{return JSON.parse(window[store].getItem(key))??fallback}catch{return fallback}};
 const put=(store,key,v)=>{try{window[store].setItem(key,JSON.stringify(v));return true}catch{return false}};
 const init=get('localStorage',savedKey,[]);
 let fav=new Set(Array.isArray(init)?init:[]);
 const view=get('sessionStorage',viewKey,{});
 const safe=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
 const fmt=(v,unit='',digits=1,sign=false)=>v==null?'—':(sign&&v>0?'+':'')+Number(v).toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits})+unit;
 const money=v=>v==null?'—':'$'+fmt(v,'',2);
 const star=r=>'<button class="fav '+(fav.has(r.t)?'on':'')+'" aria-label="'+safe(r.t)+' 관심 종목" aria-pressed="'+fav.has(r.t)+'" data-star="'+safe(r.t)+'"><svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linejoin="round"><path d="m12 2 3.1 6.5 7.1 1-5.1 5 1.2 7.1-6.3-3.4-6.3 3.4 1.2-7.1-5.1-5 7.1-1Z"/></svg></button>';
 const status=r=>r.label==='우선 검토'?'good':r.label==='이익 전망 확인'?'warn':r.score==null?'muted':'';
 const meter=r=>r.score==null?'':'<span class="meter"><i style="width:'+r.score+'%"></i></span>';
 const name=r=>'<span class="name"><b>'+safe(r.t)+'</b><small>'+safe(r.name)+'</small><em class="hide">'+safe(div?(r.income==null?'—':fmt(r.income,'원/년',0)):r.label)+'</em></span>';
 const pill=r=>'<span class="pill '+status(r)+'">'+safe(r.label)+'</span>';
 const pair=(a,b)=>'<span class="pair"><span>'+a+'</span><strong>'+b+'</strong></span>';
 const item=(r,i)=>{
   const index='<span class="rank">'+(r.extra&&!div?'＋':i+1)+'</span>';
   let cell=index+name(r);
   if(div)cell+='<span>'+fmt(r.yield,'% ',2)+'</span><span class="average">'+fmt(r.avg,'%',2)+'</span><span class="metric">'+fmt(r.gap,'%p',2,true)+'</span><span class="income">'+fmt(r.income,'원',0)+'</span>';
   else cell+='<span class="price">'+money(r.price)+'</span><span>'+fmt(r.drop,'%')+'</span><span class="estimate">'+fmt(r.rev,'%',1,true)+'</span><span class="metric">'+(r.score==null?'보류':r.score+'점')+meter(r)+'</span><span class="decision">'+pill(r)+'</span>';
   cell+='<span class="arrow">›</span>';
   if(watch)cell=name(r)+'<span class="brief"><b>'+(r.score==null?'평가 보류':r.score+'점')+'</b>'+pill(r)+'</span><span class="brief" style="display:block">'+meter(r)+'</span>'+pair('주가',safe(r.priceText))+pair('52주 고점 대비',fmt(r.drop,'%'))+pair('FY27 전망 · 90일 변화',fmt(r.rev,'%',1,true))+pair('시세 기준일',safe(r.day||'—'))+'<span class="why">'+safe(r.why)+'</span>';
   return '<div class="item">'+(div?'<span class="spacer"></span>':star(r))+'<button class="'+(watch?'card':'grid')+'" data-open="'+safe(r.t)+'" aria-label="'+safe(r.t)+' '+(div?'배당 상세':'기업 분석')+'">'+cell+'</button></div>';
 };
 const headings=div?'<span>현재</span><span class="average">5년 평균</span><span>평균 대비</span><span class="income">연 배당 추정</span>':'<span class="price">주가</span><span>고점 대비</span><span class="estimate">EPS 수정률</span><span>매력도</span><span class="decision">상태</span>';
 const choices=div?[['gap','평균 대비순'],['yield','배당률순'],['years','배당 성장 연수순']]:[['score','매력도순'],['drop','낙폭순'],['rev','EPS 수정률순'],['base','편입 비중순']];
 const row=rows[0];
 if(single) root.innerHTML='<div class="tools" style="margin:0;scroll-margin-top:72px"></div><div class="foot" style="margin:0"></div>';
 else root.innerHTML='<div class="toolbar"><div class="search"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="8" cy="8" r="6"/><path d="m13 13 5 5"/></svg><input aria-label="기업 검색" type="search" placeholder="기업명 또는 티커"></div><select aria-label="정렬 기준">'+choices.map(k=>'<option value="'+k[0]+'">'+k[1]+'</option>').join('')+'</select></div><div class="tools"></div><div class="'+(watch?'':'shell')+' '+(div?'div':'')+'">'+(watch?'':'<div class="hdr"><span class="spacer"></span><div class="grid"><span class="rank">#</span><span class="name">기업</span>'+headings+'<span></span></div></div>')+'<div class="body '+(watch?'deck':'')+'"></div></div><div class="foot"></div>';
 const select=root.querySelector('select'),input=root.querySelector('input'),tools=root.querySelector('.tools');
 if(input){
  input.value=view.term||'';
  if(choices.some(c=>c[0]===view.order))select.value=view.order;
 }
 function draw(){
   if(single){
    tools.innerHTML='<div style="display:flex;align-items:center">'+star(row)+'<span>'+(fav.has(row.t)?'관심 종목에 저장됨':'별표로 관심 종목에 추가')+'</span></div>'+(data.inline?'<button type="button" class="return512" style="text-decoration:underline;text-underline-offset:3px">목록으로 ↑</button>':'');
    if(data.inline)tools.querySelector('.return512').onclick=e=>{e.currentTarget.blur();document.getElementById('list512')?.scrollIntoView({block:'start'})};
    return;
   }
   const term=input.value.toLowerCase().trim(),key=select.value;
   let list=rows.filter(r=>watch?fav.has(r.t):!r.extra||term);
   list.sort((a,b)=>(watch?0:Number(!!a.extra)-Number(!!b.extra))||Number(a[key]==null)-Number(b[key]==null)||(key==='base'||key==='drop'?a[key]-b[key]:b[key]-a[key])||a.base-b.base);
   const positions=new Map(list.map((r,i)=>[r.t,i]));
   list=list.filter(r=>[r.t,r.name,r.alt].join(' ').toLowerCase().includes(term));
   tools.innerHTML='<span>'+list.length+'개 기업'+(list.some(r=>r.extra)?' · ＋ 추가 관찰':'')+'</span><span>'+(div?'최근 12개월 기준':watch?'이 브라우저에 저장':'종목을 누르면 기업 분석으로 이동')+'</span>';
   root.querySelector('.body').innerHTML=list.map(r=>item(r,positions.get(r.t))).join('')||'<div class="empty">'+(watch&&!term?'매수 타이밍에서 종목을 선택한 뒤 상세 위의 별표를 눌러보세요.':'일치하는 기업이 없어요.')+'</div>';
   put('sessionStorage',viewKey,{term:input.value,order:key});
 }
 draw();
 if(single&&data.focus)requestAnimationFrame(()=>tools.scrollIntoView({block:'start'}));
 if(input){input.oninput=draw;select.onchange=draw}
 root.onclick=e=>{
  const a=e.target.closest('button');if(!a)return;
  const t=a.dataset.star;
  if(t){
   if(fav.has(t))fav.delete(t);else fav.add(t);
   if(!put('localStorage',savedKey,[...fav]))root.querySelector('.foot').textContent='브라우저 저장이 차단되어 관심 종목을 유지할 수 없어요.';
   draw();return;
  }
  if(a.dataset.open){
   put('sessionStorage',viewKey+'.return',a.dataset.open);
   setTriggerValue('pick',a.dataset.open);
  }
 };
 const resume=get('sessionStorage',viewKey+'.return','');
 if(resume&&!single){
   put('sessionStorage',viewKey+'.return','');
   const target=[...root.querySelectorAll('[data-open]')].find(a=>a.dataset.open===resume);
   if(target)requestAnimationFrame(()=>target.scrollIntoView({block:'nearest'}));
 }
}
"""
board510=st.components.v2.component('stock_board_510',html='<div id="board"></div>',css=BOARD_STYLE,js=BOARD_JS)

def show_board510(rows,mode):
    result=board510(data={"rows":rows,"mode":mode},key="board510_"+mode,on_pick_change=lambda:None)
    picked=result.pick
    if picked and any(r["t"]==picked for r in rows):
        if mode=="div":
            st.switch_page(DIV_DETAIL,query_params={"ticker":picked})
        elif mode=="watch":
            st.switch_page(COMPANY_PAGE,query_params={"ticker":picked,"via":mode})

from threading import Lock,Thread
import time

@st.cache_resource
def board_cache510():
    return {"lock":Lock(),"busy":False,"next":0,"quotes":{},"reports":{},"checked":0,"message":""}


def update_board510(symbols,force=False):
    # One process-wide, paced worker. No UI calls or personal data in the worker.
    cache=board_cache510()
    due=[]
    for symbol in symbols:
        day,saved=last_good59(symbol)
        if force or age59(day)>1 or not saved:
            due.append(symbol)
    if not due:
        return
    with cache["lock"]:
        if cache["busy"] or time.monotonic()<cache["next"]:
            return
        cache.update(busy=True,checked=0,message="")
    def run():
        misses=0
        try:
            for symbol in due:
                try:
                    q=fetch59(symbol)
                    if q["price"] and q["forecast"] and q["high"] and q["eps"] is not None and not any("저장" in x for x in q["flags"]):
                        with cache["lock"]:
                            cache["quotes"][symbol]=q
                        misses=0
                    else:
                        misses+=1
                except Exception:
                    misses+=1
                with cache["lock"]:
                    cache["checked"]+=1
                if misses>=3:
                    break
                time.sleep(2.5)
        finally:
            with cache["lock"]:
                cache.update(busy=False,next=time.monotonic()+(900 if misses>=3 else 3600),
                    message="조회 지연으로 갱신을 멈췄어요. 기존 자료를 유지합니다." if misses>=3 else "목록 갱신을 마쳤어요.")
    Thread(target=run,daemon=True,name="market-quote-refresh").start()


# V5.12. Values in USD by company, independent of SPY's free-float weights.
CAP_URL511="https://www.slickcharts.com/sp500"
CAP_DAY511="2026-12-17"
CAP_BASE511={'AAPL': 4777382171590,
 'GOOGL': 3410771150492,
 'NVDA': 3304032000000,
 'MSFT': 3262542626336,
 'AMZN': 2800862336573,
 'AVGO': 1835069245444,
 'META': 1799471142532,
 'TSLA': 1476359045589,
 'BRK-B': 1196748057507,
 'LLY': 1178423609192,
 'MU': 947254765396,
 'WMT': 943992470420,
 'AMD': 826347759550,
 'JPM': 797474224334,
 'V': 786992596134,
 'XOM': 611867049710,
 'JNJ': 605888698919,
 'MA': 561834543560,
 'ABBV': 500452831404,
 'CSCO': 494272613724,
 'PLTR': 466550995891,
 'COST': 450695448535,
 'KO': 399349895660,
 'PG': 397956412304,
 'CVX': 384543320168,
 'PANW': 377908763000,
 'ORCL': 375119514387,
 'GE': 339988282288,
 'MRK': 338098585126,
 'HD': 326640945942,
 'BAC': 317375113231,
 'UNH': 309411839963,
 'INTC': 307116645000,
 'PM': 278658012008,
 'ANET': 274733154757,
 'RTX': 263885798042,
 'TXN': 262834152383,
 'TMO': 262128490618,
 'MS': 261986471344,
 'CAT': 259700251947,
 'AMAT': 256921616989,
 'IBM': 256353622027,
 'AMGN': 253910885255,
 'NFLX': 248629820775,
 'CRWD': 248131571379,
 'LRCX': 247019817737,
 'GS': 235134467973,
 'WFC': 230022784241,
 'LIN': 225312809728,
 'DELL': 217974369696}
# Max peak-to-subsequent-trough close drawdown. All 24 US sessions are required.
COVID_CLOSE511={'NKE': -38.749634,
 'LULU': -47.292172,
 'PEP': -28.741861,
 'ANET': -31.207292,
 'MCD': -36.48955,
 'ORCL': -28.301206,
 'WFC': -47.06499,
 'LRCX': -43.720232,
 'DIS': -39.30644,
 'LIN': -32.578208,
 'GS': -43.129819,
 'AMAT': -43.643377,
 'CRWD': -50.007574,
 'TXN': -29.767899,
 'NFLX': -22.618397,
 'CAT': -33.058819,
 'IBM': -37.32972,
 'TMO': -24.854297,
 'INTC': -33.527045,
 'AMGN': -18.263366,
 'RTX': -50.534583,
 'PM': -33.087907,
 'BAC': -48.120514,
 'UNH': -36.176345,
 'MRK': -19.97107,
 'HD': -38.405801,
 'GE': -51.546392,
 'PANW': -46.784942,
 'CVX': -51.038466,
 'KO': -37.535339,
 'PG': -22.888714,
 'COST': -13.647859,
 'ABBV': -32.076663,
 'CSCO': -29.135535,
 'WMT': -13.139659,
 'MA': -40.997213,
 'XOM': -47.878686,
 'JNJ': -25.87207,
 'MS': -50.612682,
 'DELL': -45.875516,
 'AMD': -34.278441,
 'V': -36.364912,
 'JPM': -42.519459,
 'MU': -42.540423,
 'BRK-B': -29.30275,
 'TSLA': -60.626539,
 'LLY': -16.864521,
 'META': -32.865883,
 'AVGO': -46.824415,
 'AMZN': -22.744702,
 'GOOGL': -30.870827,
 'NVDA': -37.591357,
 'MSFT': -27.691158,
 'AAPL': -30.668686}
LATER511={"PLTR","GEV","VLTO","KVUE","CEG","GEHC","SOLV","ABNB","DASH","COIN","APP"}


def parse_caps511(text):
    # Parse only numeric fields from the constituent list. Never execute remote JS.
    body=text.split("sp500List:[",1)[1].split("]",1)[0]
    raw={}
    for symbol,val in re.findall(r'\bsymbol:"([A-Z.\-]+)"[^{}]*?\bmarketCap:([0-9.e+\-]+)',body):
        symbol=symbol.replace(".","-")
        value=positive59(val)
        if not re.fullmatch("[A-Z]{1,6}(-[A-Z])?",symbol) or symbol in raw or not value:
            raise ValueError("시총 자료 불일치")
        raw[symbol]=value
    merged={}
    for t,v in raw.items():
        key={"GOOG":"GOOGL","FOX":"FOXA","NWS":"NWSA"}.get(t,t)
        merged[key]=merged.get(key,0)+v
    if len(merged)!=500 or not {"GOOG","GOOGL","AAPL","MSFT","NVDA"}<=set(raw):
        raise ValueError("구성 기업 수 확인 필요")
    return dict(sorted(merged.items(),key=lambda x:-x[1])[:50])


@st.cache_data(ttl=21600,show_spinner=False,max_entries=3)
def cap_snapshot511(usday):
    path=SNAPSHOT_PATH.parent/"sp500_caps511.json"
    try:
        req=Request(CAP_URL511,headers={"User-Agent":"Mozilla/5.0","Accept":"text/html"})
        with urlopen(req,timeout=9) as f:
            caps=parse_caps511(f.read(2500000).decode("utf-8"))
        try:
            persist_snapshot(path,{"day":usday,"caps":caps})
        except OSError:
            pass
        return caps,usday,False
    except Exception:
        pass
    try:
        payload=json.loads(path.read_text(encoding="utf-8"))
        day,items=payload["day"],payload["caps"]
        if (CAP_DAY511<=day<=usday and len(items)==50 and
            all(re.fullmatch(r"[A-Z]{1,6}(-[A-Z])?",t) and positive59(v) for t,v in items.items())):
            return dict(sorted(items.items(),key=lambda p:-float(p[1]))),day,True
    except (TypeError,AttributeError,KeyError,ValueError,OSError):
        pass
    return CAP_BASE511,CAP_DAY511,True


def historic_drop511(close):
    clean=close.dropna().sort_index()
    if len(clean)!=24 or clean.index.has_duplicates or (clean<=0).any():
        return None
    if str(clean.index[0].date())!=COVID_START or str(clean.index[-1].date())!="2020-03-23":
        return None
    return round(100*float((clean/clean.cummax()-1).min()),6)


@st.cache_data(ttl=86400,show_spinner=False,max_entries=8)
def history_missing511(symbols):
    if not symbols:
        return {}
    out={}
    try:
        hist=yf.download(tickers=list(symbols),start=COVID_START,end=COVID_END,auto_adjust=False,
                         interval="1d",progress=False,threads=3,timeout=6,multi_level_index=True)
        for t in symbols:
            out[t]=historic_drop511(get_hist_series(hist,"Close",t))
    except Exception:
        pass
    return out


def compare511(t,drop,history):
    if t in LATER511:
        return "미상장"
    if history is None or drop is None:
        return "자료 부족"
    return "도달" if drop<=history else "미도달"


def universe510():
    day=pd.Timestamp.now(tz="America/New_York").date().isoformat()
    caps,asof,saved=cap_snapshot511(day)
    names={t:KOREAN_NAMES.get(t,t) for t in caps}
    extras=[t for t in dict.fromkeys(["JPM","GOOGL","PEP","MCD","NKE","LULU",*SEED_CODES,"MS","DELL"]) if t not in names]
    snap={"day":asof,"caps":caps,"saved":saved,"rows":[[n,t] for t,n in names.items()]}
    return snap,("시총 조회 지연 · 저장한 "+asof+" 시총 기준" if saved else ""),names,extras


def rows510(names,extras):
    cache=board_cache510()
    with cache["lock"]:
        quotes=cache["quotes"].copy()
        reports=cache["reports"].copy()
    rows=[]
    for i,t in enumerate(list(names)+extras,1):
        q=quotes.get(t)
        if not q or not 0<=age59(q["when"])<=7 or (q.get("forecast") and q["forecast"].get("saved") and age59(q["forecast"]["saved"])>7):
            q=resolve59(t,{},None,{},None,{},None)
        report=reports.get(t) or EPS57.get(t)
        total,label,why,parts,notes=score59(q,report)
        rows.append(dict(t=t,base=i,name=names.get(t,KOREAN_NAMES.get(t,t)),extra=t in extras,
                         score=total,drop=parts[0][1],rev=parts[2][1],high=q.get("high"),price=q["price"],day=q["when"],priceText=show56(q["price"],"usd"),
                         label=label,why=notes[0] if notes else why))
    return rows


def heading510(kicker,title,desc):
    st.html(FUND_STYLE)
    st.html(f'<div class="f56"><div class="eyebrow">{kicker}　/　V5.12</div><div class="h">{title}</div><div class="sub">{desc}</div></div>')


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



# V5.12 · The timing screen uses Streamlit's original dataframe grid.
SORT512=("시가총액순","낙폭 큰 순","매력점수순")


def table_rows512(rows,query,order):
    term=query.strip().casefold()
    def sort_key(r):
        value=r["drop"] if order==SORT512[1] else r["score"] if order==SORT512[2] else r["base"]
        if order==SORT512[2] and value is not None:
            value=-value
        return (r["extra"],value is None,value or 0,r["base"])
    records=[]
    for position,r in enumerate(sorted(rows,key=sort_key),1):
        if r["extra"] and not term:
            continue
        if term and term not in (r["name"]+" "+r["t"]).casefold():
            continue
        high=positive59(r.get("high"))
        drop=max(0.,-r["drop"]) if r["drop"] is not None else None
        crisis=-r["covid"] if r["covid"] is not None else None
        gap=crisis-drop if None not in (drop,crisis) else None
        near=proximity_label(gap) if gap is not None else ("⚪ 미상장" if r["status"]=="미상장" else "⚪ 자료 부족")
        records.append({
            "순위":str(position) if not r["extra"] else "＋",
            "기업명":r["name"],"티커":r["t"],"현재가":r["price"],
            "현재 하락률(%)":drop,"매력점수":r["score"],
            "팬데믹 하락 기준(%)":crisis,"팬데믹 달성률(%)":calc_progress(drop,crisis),
            "팬데믹 근접도":near,"52주 최고가":high,"하락 상태":drop_band(drop),
            "팬데믹까지 남은 폭(%p)":max(0.,gap) if gap is not None else None,
            **{f"{n}% 하락 가격":high*(1-n/100) if high else None for n in (30,35,40,45,50)},
        })
    return records


size512=st.components.v2.component(
    "timing_size_512",
    html='<div style="width:100%;height:1px"></div>',
    js="""
    export default function({parentElement,setStateValue,data}) {
      const el=parentElement.querySelector('div');
      let narrow=data.narrow;
      const observer=new ResizeObserver(([entry])=>{
        const w=entry.contentRect.width;
        if(w>0 && (w<650)!==narrow){
          narrow=w<650;
          setStateValue('narrow',narrow);
        }
      });
      observer.observe(el);
      return ()=>observer.disconnect();
    }
    """
)


def show_table512(rows):
    # Bind each event to the order at the time of the click, even after a quote refresh.
    from hashlib import sha256
    size=size512(key="size512",data={"narrow":st.session_state.get("narrow512",False)},on_narrow_change=lambda:None)
    compact=bool(size.narrow)
    st.session_state.narrow512=compact
    a,b=st.columns([1.12,1],vertical_alignment="bottom")
    with a:
        order=st.radio("정렬 기준",SORT512,index=0,horizontal=True,key="sort512")
    with b:
        term=st.text_input("종목 검색",placeholder="기업명 또는 티커",key="search512",icon=":material/search:")
    entries=table_rows512(rows,term,order)
    if not entries:
        st.info("일치하는 기업이 없어요. 검색어를 지우면 전체 목록이 나옵니다.")
        return
    if not compact:
        st.subheader("종목 테이블")
    st.caption("종목을 눌러 상세 보기 · 표를 옆으로 밀어 더 보기" if compact else "종목을 누르면 표 아래에 기업 분석이 열립니다. 오른쪽으로 넘기면 하락률별 가격도 볼 수 있어요.")
    tickers=tuple(e["티커"] for e in entries)
    key="grid512_"+sha256(("|".join(tickers)).encode()).hexdigest()[:16]
    key+=("_m" if compact else "_d")+str(st.session_state.get("pickid512",0))
    def pick():
        selection=st.session_state[key]["selection"]
        cells=selection.get("cells",[])
        if cells:
            i=cells[0][0]
            if 0<=i<len(tickers):
                st.session_state.pickid512=st.session_state.get("pickid512",0)+1
                st.session_state.chosen511=tickers[i]
                st.session_state.focus511=True
    records=pd.DataFrame(entries)
    numeric=[c for c in records.columns if c not in ("순위","기업명","티커","팬데믹 근접도","하락 상태")]
    records[numeric]=records[numeric].apply(pd.to_numeric,errors="coerce")
    if compact:
        records["팬데믹 근접도"]=records["팬데믹 근접도"].str.replace("도달/초과","도달",regex=False)
        records["기업명"]=records["순위"]+"  "+records["기업명"]
        first=["기업명","현재 하락률(%)","매력점수","팬데믹 근접도","팬데믹 하락 기준(%)","팬데믹 달성률(%)","현재가","티커"]
        records=records[first+[c for c in records if c not in first and c!="순위"]]
    col=st.column_config
    st.dataframe(records,width="stretch",hide_index=True,placeholder="—",height=min(423,39+len(records)*35),
        key=key,selection_mode="single-cell",on_select=pick,
        column_config={
            "순위":col.TextColumn("순위",width=52,pinned=True,help="검색 전 정렬 순위입니다. ＋는 상위 50개 외 추가 관찰 기업입니다."),
            "기업명":col.TextColumn("기업명",width=105 if compact else 124,pinned=True),
            "티커":col.TextColumn("티커",width=68),
            "현재가":col.NumberColumn("현재가",width=85,format="$%.2f"),
            "현재 하락률(%)":col.ProgressColumn("현재 하락률",min_value=0,max_value=100,width=96 if compact else 117,format="%.1f%%",help="52주 장중 최고가에서 하락한 폭입니다. 숫자가 클수록 많이 내렸습니다."),
            "매력점수":col.NumberColumn("점수" if compact else "매력점수",width=57 if compact else 86,format="%d점",help="100점 만점입니다. —는 평가 보류이며 상세에서 사유를 확인할 수 있습니다."),
            "팬데믹 하락 기준(%)":col.NumberColumn("팬데믹 기준",format="%.1f%%",width=101,help="2020년 2월 19일~3월 23일 종가 기준 최대 낙폭입니다."),
            "팬데믹 달성률(%)":col.ProgressColumn("팬데믹 달성률",min_value=0,max_value=100,width=130,format="%.1f%%",help="현재 낙폭을 당시 최대 낙폭으로 나눈 값입니다. 도달하거나 초과하면 100%로 표시합니다."),
            "팬데믹 근접도":col.TextColumn("팬데믹" if compact else "팬데믹 근접도",width=95 if compact else 128,help="남은 폭이 3%p 이내면 매우 근접, 7%p 이내면 근접, 12%p 이내면 조금 남음입니다."),
            "52주 최고가":col.NumberColumn("52주 최고가",format="$%.2f",width=105),
            "하락 상태":col.TextColumn("하락 상태",width=110),
            "팬데믹까지 남은 폭(%p)":col.NumberColumn("팬데믹까지 남은 폭",format="%.1f%%p",width=154),
            **{f"{n}% 하락 가격":col.NumberColumn(f"{n}%",format="$%.2f",width=95,
                help=f"52주 최고가에서 {n}% 하락한 가격") for n in (30,35,40,45,50)},
        })
    st.caption("하락률은 떨어진 폭을 양수로 표시합니다. 매력점수의 —는 평가 보류입니다.")


def screen510(watch=False):
    if watch:
        heading510("WATCHLIST","관심 종목","별표로 담은 기업의 낙폭과 이익 변화를 모아 봅니다.")
    else:
        st.html('<style>.st-key-size512{height:0!important;margin:0!important} [data-testid="stMainBlockContainer"]:has(#list512) [data-testid="stVerticalBlock"]{gap:.65rem}</style><div id="list512" style="scroll-margin-top:65px"></div>'+FUND_STYLE)
        st.title("매수 타이밍")
        st.caption("S&P 500 시총 상위 50개 기업 · 2020년 팬데믹 낙폭 비교")
    snap,notice,names,extras=universe510()
    symbols=list(names)+extras
    cache=board_cache510()
    update_board510(symbols)
    rows=rows510(names,extras)
    if watch:
        show_board510(rows,"watch")
        st.caption("관심 종목은 현재 브라우저에만 저장됩니다. 다른 기기와 동기화되지 않으며 현재 분석 대상만 표시됩니다.")
        st.page_link(TIMING_PAGE,label="매수 타이밍에서 종목 찾기",icon=":material/search:")
    else:
        hist={**COVID_CLOSE511,**history_missing511(tuple(t for t in symbols if t not in COVID_CLOSE511 and t not in LATER511))}
        for r in rows:
            r["covid"]=hist.get(r["t"])
            r["status"]=compare511(r["t"],r["drop"],r["covid"])
        mainrows=rows[:len(names)]
        days=sorted(set(r["day"] for r in mainrows if r["day"]))
        period=(" ~ ".join([days[0],days[-1]]) if len(days)>1 else days[0]) if days else "확인 중"
        ref=f'{"저장 시총" if notice else "시총 조회"} {snap["day"]}'
        st.caption(f'{ref} · 시세 {period} (미국, 지연 가능)')
        active=st.session_state.get("chosen511")
        if active not in symbols:
            active=None
        focus=st.session_state.pop("focus511",False)
        show_table512(rows)
        if active:
            r=next(row for row in rows if row["t"]==active)
            st.divider()
            board510(data={"rows":[{"t":active}],"mode":"one","inline":True,"focus":focus},
                     key="star512_"+active,on_pick_change=lambda:None)
            inline511(active,r,snap,names,extras)
        else:
            st.caption("🔴 도달/초과 · 🟠 매우 근접 · 🟡 근접 · 🟢 조금 남음 · ⚪ 아직 멂")
        with st.expander("표 읽는 법과 자료 출처"):
            if notice:
                st.caption(notice)
            st.markdown(f"""- **시총**은 [Slickcharts의 S&P 500 구성 종목]({CAP_URL511}) 시총을 기업 단위로 합산합니다. 알파벳의 두 종류 주식은 GOOGL로 묶습니다. 순위는 현재 정렬 기준이며 검색해도 유지됩니다.
- **52주 고점 대비**는 최근 주가를 52주 장중 최고가와 비교합니다.
- **팬데믹 낙폭**은 2020년 2월 19일~3월 23일 중 앞선 최고 종가에서 이후 종가까지 가장 많이 내린 비율입니다. 현재 낙폭과 기준 가격이 다릅니다. 도달 여부는 반올림 전 값으로 판단하며 바닥을 의미하지 않습니다.
- **미상장**은 당시 아직 거래 전인 기업, **자료 부족**은 비교에 필요한 시세가 확인되지 않은 경우입니다.
- **매력점수**는 낙폭 40점, 이익 유지 35점, 전망 변화 25점입니다. 평가 보류 사유는 해당 기업을 누르면 볼 수 있어요.
- **주가와 실적**은 Yahoo Finance와 SEC 공시를 사용합니다. 표에는 최대 7일 이내 저장 시세가 표시됩니다. 상세 조회 시 최신 자료에 따라 점수가 달라질 수 있습니다.""")
            if extras:
                st.caption("추가 검색 가능 · "+" / ".join(extras))
    with cache["lock"]:
        busy=cache["busy"]
        note=cache["message"]
        seconds=max(0,int(cache["next"]-time.monotonic()))
        checked=cache["checked"]
    if busy:
        st.caption(f"순차 갱신 중 · {checked}개 확인 · 다른 화면으로 이동해도 계속됩니다.")
        if st.button("진행 상황 확인",icon=":material/sync:"):
            st.rerun()
    elif seconds:
        st.caption(f"{note} 다음 전체 조회까지 약 {(seconds+59)//60}분")
        if st.button("저장한 목록 다시 읽기",icon=":material/sync:"):
            st.rerun()
    elif not watch and st.button("전체 시세 순차 갱신",icon=":material/refresh:"):
        update_board510(symbols,force=True)
        st.rerun()


@st.cache_data(ttl=86400,show_spinner=False,max_entries=75)
def crisis510(symbol):
    result=[]
    for start,end in ((COVID_START,COVID_END),(GFC_START,GFC_END)):
        if start==COVID_START and (symbol in COVID_CLOSE511 or symbol in LATER511):
            result.append(COVID_CLOSE511.get(symbol))
            continue
        try:
            df=yf.Ticker(symbol).history(start=start,end=end,auto_adjust=False,timeout=6)
            p=df["Close"].dropna().sort_index()
            if start==COVID_START:
                result.append(historic_drop511(p))
            elif len(p)<12 or (p.index[0].date()-datetime.fromisoformat(start).date()).days>7 or (datetime.fromisoformat(end).date()-p.index[-1].date()).days>7:
                result.append(None)
            else:
                result.append(float((p/p.cummax()-1).min()*100))
        except Exception:
            result.append(None)
    return result


def crisis_panel510(t,d):
    with st.expander("과거 위기 때의 낙폭과 하락률별 가격"):
        if d["high"]:
            st.caption(f'52주 장중 고점 {fmt_money(d["high"])} 기준 · 목표 매수가를 뜻하지 않습니다.')
            st.dataframe(pd.DataFrame([{"고점 대비":f"−{n}%","해당 가격":fmt_money(d["high"]*(1-n/100))} for n in (10,15,20,25,30,35,40,45,50)]),hide_index=True,width="stretch")
        if st.button("과거 위기 낙폭 조회",key="crisis_"+t):
            with st.spinner("종가를 비교하고 있어요…"):
                vals=crisis510(t)
            for label,v in zip(("팬데믹 · 2020.02.19~03.23","금융위기 · 2007.10.09~2009.03.09"),vals):
                st.write(label+"　"+(f"**{v:.1f}%**" if v is not None else "자료 부족"))
            st.caption("해당 기간 종가 기준 최대 낙폭입니다. 현재 52주 장중 고점 대비 하락률과는 기준이 다릅니다.")
        links=build_external_links(t)
        st.markdown("　·　".join(f"[{k}]({v})" for k,v in links.items()))


def dividend_board510():
    heading510("DIVIDEND INCOME","배당 분석","평소보다 배당률이 높은 기업을 찾고, 같은 금액을 투자했을 때의 배당금을 비교하세요.")
    amount=st.number_input("가정 투자금 (만원)",min_value=1,max_value=10000000,value=st.session_state.get("budget510",1000),step=100,key="amount_enter510")
    st.session_state["budget510"]=amount
    with st.expander("배당 성장 연수와 업종 필터"):
        years=st.slider("최소 연속 배당 성장 연수",25,65,25)
        sectors=st.multiselect("업종",sorted({i["sector"] for i in DIVIDEND_ARISTOCRATS}))
    with st.spinner("배당 내역과 5년 평균을 확인하고 있어요…"):
        df,*_=load_dividend_data(DIVIDEND_ARISTOCRATS)
    rows=[]
    for i,r in df.iterrows():
        if r["연속 배당성장 연수"]<years or (sectors and r["섹터"] not in sectors):
            continue
        t=r["티커"]
        y=number56(r["현재 배당률(%)"])
        rows.append({"t":t,"name":KOREAN_NAMES.get(t,r["기업명"]),"alt":r["기업명"],"base":int(i)+1,
           "yield":y,"avg":number56(r["5년 평균 배당률(%)"]),"gap":number56(r["배당률 갭(%p)"]),
           "years":int(r["연속 배당성장 연수"]),"price":number56(r["현재가"]),
           "income":round(amount*100*y) if y is not None else None})
    st.caption(f"{amount:,}만원을 투자했을 때의 세전 연 배당금 추정치입니다. 최근 12개월 배당률을 적용하며 환율 변동과 수수료는 제외합니다.")
    if not rows:
        st.info("필터에 해당하는 기업이 없어요.")
    else:
        if not any(r["yield"] is not None for r in rows):
            st.warning("배당 자료를 불러오지 못했어요. 잠시 후 다시 조회해주세요.")
        show_board510(rows,"div")
    st.caption("평균 대비는 현재 배당률에서 최근 5년 월말 배당률 평균을 뺀 값입니다. 배당금이 줄어들 위험도 확인하세요.")
    if st.button("배당 자료 다시 조회",icon=":material/refresh:"):
        load_dividend_data.clear()
        st.rerun()



def fundamentals56():
    snapshot,notice,names,extras=universe510()
    via=st.query_params.get("via","timing")
    wanted=st.query_params.get("ticker","")
    choices=list(names)+extras
    if via=="div" and wanted in {i["ticker"] for i in DIVIDEND_ARISTOCRATS}:
        if st.button("배당 상세로 돌아가기",icon=":material/arrow_back:"):
            st.switch_page(DIV_DETAIL,query_params={"ticker":wanted})
    elif via=="watch":
        st.page_link(WATCH_PAGE,label="관심 종목으로 돌아가기",icon=":material/arrow_back:")
    else:
        st.page_link(TIMING_PAGE,label="매수 타이밍 목록",icon=":material/arrow_back:")
    if wanted and wanted not in choices:
        st.info("현재 분석 대상에 없는 종목입니다. 목록에서 다시 선택해주세요.")
        return
    if notice:
        st.caption(notice)
    main=wanted or ("AAPL" if "AAPL" in choices else choices[0])
    heading510("FUNDAMENTALS",escape(names.get(main,KOREAN_NAMES.get(main,main)))+" · "+escape(main),"기업 분석 · 최근 실적과 전망을 살펴보세요.")
    show_board510([{"t":main}],"one")
    other=st.selectbox("다른 기업 검색",choices,index=None,placeholder="다른 기업 검색",format_func=lambda t:f"{names.get(t,KOREAN_NAMES.get(t,t))}  ·  {t}",label_visibility="collapsed",key="jump510_"+main)
    if other and other!=main:
        st.switch_page(COMPANY_PAGE,query_params={"ticker":other,"via":"watch" if via=="watch" else "timing"})
    render_full511(main,snapshot)


def inline511(main,row,snapshot,names,extras):
    st.subheader(f'{row["name"]} ({main}) 상세')
    drop=row["drop"]
    old=row["covid"]
    if drop is not None and old is not None:
        diff=abs(drop)-abs(old)
        if abs(diff)<.05:
            msg="두 낙폭의 차이가 0.05%p 미만입니다."
        else:
            msg=f'현재 낙폭이 {abs(diff):.1f}%p 더 {"큽니다" if diff>0 else "작습니다"}.'
        st.caption(f'고점 대비 {drop:.1f}% · 팬데믹 {old:.1f}% · {msg}')
    elif row["status"]=="미상장":
        st.caption("팬데믹 비교 기간 이후 상장한 기업입니다.")
    else:
        st.caption("낙폭을 비교할 자료가 부족합니다.")
    choices=list(names)+extras
    def change():
        new=st.session_state.get("jump511")
        if new in choices:
            st.session_state.chosen511=new
            st.session_state.focus511=True
        st.session_state.jump511=None
    st.selectbox("다른 기업 선택",choices,index=None,placeholder="다른 기업 선택",format_func=lambda t:f"{names.get(t,KOREAN_NAMES.get(t,t))} · {t}",label_visibility="collapsed",key="jump511",on_change=change)
    render_full511(main,snapshot,row)


def render_full511(main,snapshot,previous=None):
    peer_line57(main)
    with st.spinner(f"{main} 재무제표를 확인하고 있어요…"):
        data=company59(main)
    primary56(data,previous)
    crisis_panel510(main,data)
    with st.expander("연도별 수치와 재무 상태"):
        if data["annual"]:
            columns=metrics56(data)+([("equity","보통주 자본","cash")] if data["financial"] else [("operating","영업이익","cash"),("debt","총차입금","cash")])
            records=[{"회계연도":str(r["year"]), **{label:show56(r.get(key),unit) for key,label,unit in columns}} for r in reversed(data["annual"])]
            st.dataframe(pd.DataFrame(records),hide_index=True,width="stretch")
            st.caption("금액은 억 달러 기준입니다. 막대그래프는 지표별로 눈금이 다릅니다.")
        else:
            st.info("조회된 연간 자료가 없습니다.")
    with st.expander("지표 읽는 법과 출처"):
        st.markdown("""- **EPS**는 주식 한 주당 순이익입니다. 최근 12개월 EPS는 시세 제공처의 집계치이며, 누락되면 동일 시점의 주가를 양수 PER로 나눠 복원하고 표시합니다. 연간 EPS는 기업의 회계연도 기준이라 기간이 다를 수 있습니다.
- **연간 희석 EPS**는 잠재 주식의 희석 효과까지 반영합니다. 주식분할 등의 영향을 줄이기 위해 한 보고서에 실린 3개년 수치를 사용합니다. 연차보고서 제출 이후의 분할은 반영되지 않을 수 있습니다.
- **FY2027(E)**는 해당 기업의 2027 회계연도에 대한 애널리스트 EPS 평균 추정치입니다. 회계연도가 확인되지 않으면 빈칸으로 두고, 2027년 실적이 공시 자료에 반영되면 추정 칸을 숨깁니다.
- **FY**는 기업이 표시한 회계연도입니다. 첫해는 기준 연도이며, 이익이 음수인 구간은 증감률 대신 흑자·적자 변화를 표시합니다.
- **경쟁사**는 사업 일부가 겹치는 기업의 티커 예시입니다.
- **PER**은 주가가 최근 12개월 EPS의 몇 배인지 보여줍니다.
- **PBR**은 주가를 주당 순자산과 비교한 값입니다. 주당 순자산이 누락되면 최근 분기 보통주 자본을 같은 분기의 보통주 수로 나눕니다. 순자산이 0 이하이거나 종류주 기준이 불명확하면 표시하지 않습니다.
- **영업이익률**은 매출에서 영업이익이 차지하는 비율입니다.
- **잉여현금흐름**은 영업활동으로 벌어들인 현금에서 설비 등에 투자한 금액을 뺀 값입니다.
- **보통주 ROE**는 보통주 귀속 순이익을 기초와 기말의 평균 보통주 자본으로 나눠 계산합니다.
- **—**는 자료가 부족하거나 비교하기 어려운 경우입니다. 전년 대비 변화는 직전 회계연도와 비교합니다.""")
        st.caption(f'시총 자료 조회일 {snapshot["day"]} · 조회 시세는 약 30분, 연간 재무제표는 1시간, SEC 공시는 하루 동안 보관합니다. 시세 조회가 불완전하면 3분 뒤 다시 조회할 수 있습니다. 정상 조회한 시세와 추정치는 서버에 종목별로 임시 보관하며 미국 기준 7일 이내 값만 사용합니다. 비자와 버크셔 해서웨이는 종류별 공시를 확인해 저장한 값입니다.')
        st.markdown(f"[{main} 재무제표 · Yahoo Finance](https://finance.yahoo.com/quote/{main}/financials/)")
    if st.button("기업 자료 다시 조회",icon=":material/refresh:"):
        company56.clear(main)
        st.session_state.focus511=True
        load_eps57.clear(main)
        quote59.clear(main)
        good_quote59.clear(main)
        st.rerun()


def watch510():
    screen510(True)


MARKET_PAGE=st.Page(market_home,title="시장 현황",icon=":material/dashboard:",default=True)
TIMING_PAGE=st.Page(screen510,title="매수 타이밍",icon=":material/monitoring:",url_path="timing")
WATCH_PAGE=st.Page(watch510,title="관심 종목",icon=":material/star_outline:",url_path="cards")
DIV_PAGE=st.Page(dividend_board510,title="배당 분석",icon=":material/payments:",url_path="dividends")
COMPANY_PAGE=st.Page(fundamentals56,title="기업 분석",url_path="company",visibility="hidden")
DIV_DETAIL=st.Page(dividend_detail510,title="배당 상세",url_path="income",visibility="hidden")
nav=st.navigation([MARKET_PAGE,TIMING_PAGE,WATCH_PAGE,DIV_PAGE,COMPANY_PAGE,DIV_DETAIL])
st.html(STYLE)
nav.run()
