import json
import re
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="투자 도우미 · V5.8",
    layout="wide",
    initial_sidebar_state="auto",
)

# -----------------------------------
# 1번 프로젝트: 매수 타이밍 도우미
# -----------------------------------
# S&P 500 추종 ETF의 주식 비중을 회사별로 합산한 관찰 목록.
# 사용자별 선택 대신 구성 변경 시에만 스냅샷을 교체한다.
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import os

SPY_SOURCE = "https://www.ssga.com/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx"
SPY_PAGE = "https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy"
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
 'MA': '마스터카드',
 'MCD': '맥도날드',
 'MDLZ': '몬델리즈',
 'META': '메타',
 'MRK': '머크',
 'MS': '모건스탠리',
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
SEED = {"day": "2026-12-15", "signature": "b5be96148b8c672a125bfff548d83452bc4b2ca603e9a640dbff807bbc5b6999",
        "rows": [[KOREAN_NAMES[t],t] for t in SEED_CODES]}


def holding_rows(raw):
    # Read the small, known XLSX worksheet without an additional Excel dependency.
    with ZipFile(BytesIO(raw)) as book:
        def read_xml(name):
            if book.getinfo(name).file_size > 4000000:
                raise ValueError("자료 크기 초과")
            return ET.fromstring(book.read(name))
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(t.text or "" for t in s.findall(".//{*}t"))
                       for s in read_xml("xl/sharedStrings.xml").findall("{*}si")]
        for row in read_xml("xl/worksheets/sheet1.xml").findall(".//{*}row"):
            out = {}
            for cell in row.findall("{*}c"):
                key = cell.get("r","").rstrip("0123456789")
                val = cell.findtext("{*}v",default="")
                if cell.get("t")=="s":
                    val = strings[int(val)]
                elif cell.get("t")=="inlineStr":
                    val = "".join(t.text or "" for t in cell.findall(".//{*}t"))
                out[key] = str(val).strip()
            yield out


def parse_spy(raw):
    rows = list(holding_rows(raw))
    if not any(r.get("B")=="SPY" for r in rows[:5]):
        raise ValueError("펀드 불일치")
    text = next(r["B"] for r in rows[:5] if r.get("A","").startswith("Holdings"))
    d,m,y = re.search(r"(\d{1,2})-([A-Za-z]{3})-(\d{4})",text).groups()
    month = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(m.lower())+1
    day = datetime(int(y),month,int(d)).date()
    if day > datetime.now(timezone.utc).date()+timedelta(days=1):
        raise ValueError("날짜 오류")
    start = next(i for i,r in enumerate(rows[:10]) if r.get("B")=="Ticker" and r.get("C")=="Identifier" and r.get("E")=="Weight")
    issuers, symbols = {},set()
    for row in rows[start+1:]:
        ticker = row.get("B","").replace(".", "-")
        identifier = row.get("C","")
        if not re.fullmatch("[A-Z]{1,6}(-[A-Z])?",ticker) or not re.fullmatch("[A-Z0-9]{9}",identifier):
            continue
        if ticker in symbols:
            raise ValueError("티커 중복")
        weight = float(row["E"])
        if not 0 <= weight < 40:
            raise ValueError("비중 오류")
        symbols.add(ticker)
        # The CUSIP issuer prefix groups multiple share classes of one company.
        issuers.setdefault(identifier[:6],[]).append((weight,ticker,row["A"]))
    if len(issuers)!=500:
        raise ValueError("500개 기업을 확인하지 못했습니다.")
    ranked = []
    for parts in issuers.values():
        primary = next((p for p in parts if p[1]=="GOOGL"),max(parts))
        _,ticker,name = primary
        ranked.append((sum(p[0] for p in parts),ticker,KOREAN_NAMES.get(ticker,name)))
    if not 97 < sum(item[0] for item in ranked) < 101:
        raise ValueError("주식 비중 불일치")
    ranked.sort(key=lambda row: (-row[0],row[1]))
    signature = sha256(" ".join(sorted(symbols)).encode()).hexdigest()
    return {"day":day.isoformat(),"signature":signature,
            "rows":[[name,ticker] for _,ticker,name in ranked[:50]]}


def saved_snapshot(path):
    try:
        snap=json.loads(path.read_text(encoding="utf-8"))
        rows=snap["rows"]
        date=datetime.strptime(snap["day"],"%Y-%m-%d").date()
        if (SEED["day"]<=date.isoformat()<=datetime.now(timezone.utc).date().isoformat()
                and re.fullmatch("[0-9a-f]{64}",snap["signature"])
                and len(rows)==len({t for _,t in rows})==50
                and all(isinstance(n,str) and n and re.fullmatch("[A-Z]{1,6}(-[A-Z])?",t) for n,t in rows)):
            return snap
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return SEED


def rebalance(previous, candidate):
    if candidate["day"] < previous["day"] or previous["signature"] == candidate["signature"]:
        return previous
    return candidate


def persist_snapshot(path, snapshot):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as tmp:
        json.dump(snapshot,tmp,ensure_ascii=False)
    try:
        os.replace(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


@st.cache_data(ttl=86400, show_spinner=False, max_entries=2)
def daily_universe(check_date):
    old = saved_snapshot(SNAPSHOT_PATH)
    try:
        req = Request(SPY_SOURCE,headers={"User-Agent":"Mozilla/5.0"})
        with urlopen(req,timeout=10) as response:
            raw=response.read(2000001)
        if len(raw)>2000000:
            raise ValueError("파일 크기 초과")
        candidate = parse_spy(raw)
    except Exception:
        return old, "최신 구성을 확인할 수 없어 마지막으로 확인한 목록을 사용합니다.", None
    if candidate["day"] < old["day"]:
        return old, "이전 날짜의 자료가 수신되어 현재 목록을 유지합니다.", None
    current = rebalance(old,candidate)
    if current is not old:
        try:
            persist_snapshot(SNAPSHOT_PATH,current)
        except OSError:
            return current, "갱신한 목록을 디스크에 저장하지 못했습니다.",candidate["day"]
    return current, "", candidate["day"]


def top_companies():
    # Check once per Korean calendar day when an analysis page is visited.
    check_date=(datetime.now(timezone.utc)+timedelta(hours=9)).date().isoformat()
    snapshot,notice,observed=daily_universe(check_date)
    st.caption(f"S&P 500 상위 50개 기업 · 선정일 {snapshot['day']}")
    if notice:
        st.caption(notice)
    with st.expander("선정 기준과 기업 목록"):
        st.caption("SPY가 보유한 주식을 기업별로 묶고 비중이 큰 50개사를 선정합니다. 구성 종목이 바뀔 때만 다시 선정합니다. 순위는 선정일 기준입니다.")
        if observed:
            st.caption(f"[SPY 보유 내역]({SPY_PAGE}) · {observed} 기준")
        records = pd.DataFrame(snapshot["rows"],columns=["기업명","티커"])
        records.insert(0,"순위",range(1,51))
        st.dataframe(records,hide_index=True,width="stretch",height=330)
    return [(name,symbol) for name,symbol in snapshot["rows"]]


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
    if sort_key == "선정 순위":
        return df.sort_values("기본순서").reset_index(drop=True)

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
    work.loc[work["현재 배당률(%)"].isna() | work["배당률 갭(%p)"].isna(), "배당 매력 점수"] = float("nan")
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
    card_df = pick_dividend_card_candidates(df.dropna(subset=["배당 매력 점수"]), top_n=6)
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
                    if st.button("이 종목 보기", key=f"div_card_{row['티커']}", width="stretch"):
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
        work = work.dropna(subset=["현재 하락률(%)"]).sort_values(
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
                    if st.button("메인 페이지에서 보기", key=f"{section_key}_{mode}_{row['티커']}", width="stretch"):
                        st.session_state["timing_selected_label"] = quick_label
                        st.toast(f"{row['티커']} 선택값을 저장했어요. 매수 타이밍에서 바로 이어서 볼 수 있습니다.")


# -----------------------------------
# Fear & Greed / FX
# -----------------------------------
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


            rows.append(
                {
                    "기업명": company_name,
                    "티커": ticker,
                    "기본순서": base_rank_map[ticker],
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
    st.title("매수 타이밍")
    companies = top_companies()
    st.caption("현재 하락률을 코로나19와 금융위기 당시의 최대 낙폭과 비교합니다.")

    with st.sidebar:
        st.header("낙폭 필터")
        show_only_near = st.checkbox("팬데믹 근접 종목만 보기", value=False, key="timing_show_only_near")
        sort_key = st.selectbox(
            "정렬 기준",
            [
                "선정 순위",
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
        if st.button("시세 다시 조회", key="timing_clear_cache"):
            load_market_data.clear()
            st.rerun()

    fg = load_fear_and_greed()
    fx = load_usdkrw()
    df = load_market_data(companies)

    if df.empty:
        st.error("데이터를 불러오지 못했습니다.")
        st.stop()

    work_df = df.copy()

    if show_only_near:
        work_df = work_df[work_df["팬데믹 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"])]

    work_df = sort_work_df(work_df, sort_key)
    work_df.insert(0, "순위", work_df["기본순서"])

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
            width="stretch",
            hide_index=True,
            column_config={
                "순위": st.column_config.NumberColumn("선정 순위", format="%d"),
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
            st.write(f"**선정 순위:** {selected['순위']}")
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
            st.dataframe(price_df, width="stretch", hide_index=True)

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
            width="stretch",
            hide_index=True,
            column_config={
                "순위": st.column_config.NumberColumn("선정 순위", format="%d"),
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
            st.dataframe(compare_df, width="stretch", hide_index=True)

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
            width="stretch",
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
    st.title("종목 카드")
    companies = top_companies()
    st.caption("위기별 낙폭과 현재 하락률을 비교합니다.")
    st.caption("카드에서 종목을 찍어두면 매수 타이밍 화면의 종목 선택값으로 이어집니다.")

    with st.sidebar:
        st.header("카드 설정")
        card_count = st.selectbox("섹션당 카드 수", [3, 6, 9], index=1, key="timing_card_count")
        show_gfc_cards = st.checkbox("2008 금융위기 카드 보기", value=True, key="timing_show_gfc_cards")
        st.caption("메인 표 대신 카드로 후보를 먼저 거르는 용도에 맞췄습니다.")
        st.divider()
        if st.button("시세 다시 조회", key="timing_card_clear_cache"):
            load_market_data.clear()
            st.rerun()

    df = load_market_data(companies)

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
    st.title("배당 분석")
    st.caption("배당귀족주(Dividend Aristocrats) 중심으로 현재 배당률, 5년 평균 배당률, 세후 실수령 배당금 계산을 같이 보도록 만들었습니다.")
    st.caption("5년 평균 배당률은 yfinance 배당 이벤트와 월말 종가를 이용해 서버에서 직접 계산한 TTM 배당률 평균입니다.")

    with st.sidebar:
        st.header("배당 필터")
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
        if st.button("시세 다시 조회", key="div_clear_cache"):
            load_dividend_data.clear()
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
    missing = work_df.loc[work_df["현재 배당률(%)"].isna(), "티커"].tolist()
    if missing:
        st.caption("현재 배당률 미확인 · " + ", ".join(missing))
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
        width="stretch",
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
    <div class="head"><div><div class="kicker">US MARKETS　/　V5.8</div>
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


# V5.8 — 선택 기업의 주당순이익과 실적을 보여준다.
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
    try:
        info=ticker.info or {}
    except Exception:
        info={}
    bank = symbol in BANK_CODES or str(info.get("industry","")).startswith("Banks")
    financial = bank or symbol=="BRK-B" or str(info.get("industry","")).startswith("Insurance")
    series=annual56(profit,flows,sheet)
    static=False
    if symbol=="AAPL" and not series:
        static=True
        series=[dict(year=y,month=9,revenue=r*1e6,operating=o*1e6,net=n*1e6,
                     margin=percent56(o,r),fcf=(cash-cap)*1e6)
                for y,r,o,n,cash,cap in APPLE_REPORTS]
    stamp=number56(info.get("regularMarketTime"))
    try:
        stamp=pd.to_datetime(stamp,unit="s",utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d") if stamp else ""
    except Exception:
        stamp=""
    pe=number56(info.get("trailingPE"))
    eps=number56(info.get("trailingEps"))
    if (eps is not None and eps<=0) or (pe is not None and pe<=0):
        pe=None
    return dict(ticker=symbol,annual=series,price=number56(info.get("currentPrice") or info.get("regularMarketPrice")),
                eps=eps,pe=pe,pbr=number56(info.get("priceToBook")),when=stamp,bank=bank,
                financial=financial,static=static,currency=info.get("financialCurrency") or "USD")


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


def primary56(data):
    annual=data["annual"]
    head=f'<div class="head">{escape(data["ticker"])} · 최근 시세</div>'
    note="미국 기준 "+data["when"] if data["when"] else "시세 기준일 미확인"
    if data["price"] is None:
        note="시세를 불러오지 못했습니다"
    cells=[("주가","price","usd"),("EPS · 최근 12개월","eps","usd"),("PER · 최근 12개월","pe","multiple"),("PBR","pbr","multiple")]
    quote=''.join(f'<div><small>{name}</small><b>{show56(data[key],unit)}</b></div>' for name,key,unit in cells)
    st.html(f'<div class="f56"><div class="band" style="margin-bottom:9px">{head}<div class="sub">{note}</div></div><div class="quote">{quote}</div></div>')
    panel=st.empty()
    report, status=load_eps57(data["ticker"])
    forecast=forecast58(data["ticker"]) if report and report[3]<2027 else None
    panel.html(eps_panel57(data["ticker"],report,status,forecast))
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
EPS57 = {'AAPL': (320193, '0000320193-26-000026', '2026-11-03', 2026, (6.08, 7.46, 8.98)),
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
FY27_ANCHORS = {'AAPL': (2026, '2026-09-26'),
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


@st.cache_data(ttl=3600, show_spinner=False, max_entries=80)
def forecast58(symbol):
    if symbol not in FY27_ANCHORS:
        return None
    try:
        tk=yf.Ticker(symbol)
        # Trigger the public loader. In yfinance 1.2.0 the table omits endDate,
        # so keep the raw dated entries from the same response for validation.
        _=tk.earnings_estimate
        entries=getattr(getattr(tk,"_analysis",None),"_earnings_trend",None)
        return estimate58(symbol,entries)
    except Exception:
        return None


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


def fundamentals56():
    st.html(FUND_STYLE)
    st.html('<div class="f56"><div class="eyebrow">FUNDAMENTALS　/　V5.8</div><div class="h">기업 분석</div><div class="sub">한 주당 순이익과 매출이 어떻게 변했는지 확인하세요.</div></div>')
    today=(datetime.now(timezone.utc)+timedelta(hours=9)).date().isoformat()
    snapshot,notice,observed=daily_universe(today)
    if notice:
        st.caption(notice)
    names={**KOREAN_NAMES,**{code:name for name,code in snapshot["rows"]}}
    choices=[code for _,code in snapshot["rows"]]
    def title(t):
        return f"{names.get(t,t)}  ·  {t}"
    main=st.selectbox("분석 기업 · S&P 500 상위 50개",choices,format_func=title,
                      index=choices.index("AAPL") if "AAPL" in choices else 0,key="company56_main")
    peer_line57(main)
    with st.spinner(f"{main} 재무제표를 확인하고 있어요…"):
        data=company56(main)
    primary56(data)
    with st.expander("연도별 수치와 재무 상태"):
        if data["annual"]:
            columns=metrics56(data)+([("equity","보통주 자본","cash")] if data["financial"] else [("operating","영업이익","cash"),("debt","총차입금","cash")])
            records=[{"회계연도":str(r["year"]), **{label:show56(r.get(key),unit) for key,label,unit in columns}} for r in reversed(data["annual"])]
            st.dataframe(pd.DataFrame(records),hide_index=True,width="stretch")
            st.caption("금액은 억 달러 기준입니다. 막대그래프는 지표별로 눈금이 다릅니다.")
        else:
            st.info("조회된 연간 자료가 없습니다.")
    with st.expander("지표 읽는 법과 출처"):
        st.markdown("""- **EPS**는 주식 한 주당 순이익입니다. 위쪽의 최근 12개월 EPS는 시세 제공처의 집계치입니다. 연간 EPS는 기업의 회계연도 기준이라 기간이 다를 수 있습니다.
- **연간 희석 EPS**는 잠재 주식의 희석 효과까지 반영합니다. 주식분할 등의 영향을 줄이기 위해 한 보고서에 실린 3개년 수치를 사용합니다. 연차보고서 제출 이후의 분할은 반영되지 않을 수 있습니다.
- **FY2027(E)**는 해당 기업의 2027 회계연도에 대한 애널리스트 EPS 평균 추정치입니다. 회계연도가 확인되지 않으면 빈칸으로 두고, 2027년 실적이 공시 자료에 반영되면 추정 칸을 숨깁니다.
- **FY**는 기업이 표시한 회계연도입니다. 첫해는 기준 연도이며, 이익이 음수인 구간은 증감률 대신 흑자·적자 변화를 표시합니다.
- **경쟁사**는 사업 일부가 겹치는 기업의 티커 예시입니다.
- **PER**은 주가가 최근 12개월 EPS의 몇 배인지 보여줍니다.
- **PBR**은 주가를 주당 순자산과 비교한 값입니다.
- **영업이익률**은 매출에서 영업이익이 차지하는 비율입니다.
- **잉여현금흐름**은 영업활동으로 벌어들인 현금에서 설비 등에 투자한 금액을 뺀 값입니다.
- **보통주 ROE**는 보통주 귀속 순이익을 기초와 기말의 평균 보통주 자본으로 나눠 계산합니다.
- **—**는 자료가 부족하거나 비교하기 어려운 경우입니다. 전년 대비 변화는 직전 회계연도와 비교합니다.""")
        st.caption(f'50개 기업 선정일 {snapshot["day"]} · 시세와 일반 실적은 최대 1시간, SEC 자료는 최대 하루 동안 보관합니다. 비자와 버크셔 해서웨이는 종류별 공시를 확인해 저장한 값입니다.')
        st.markdown(f"[{main} 재무제표 · Yahoo Finance](https://finance.yahoo.com/quote/{main}/financials/)")
    if st.button("기업 자료 다시 조회",icon=":material/refresh:"):
        company56.clear(main)
        load_eps57.clear(main)
        forecast58.clear(main)
        st.rerun()


nav = st.navigation([
    st.Page(market_home, title="시장 현황", icon=":material/dashboard:", default=True),
    st.Page(fundamentals56, title="기업 분석", icon=":material/analytics:", url_path="company"),
    st.Page(render_timing_page, title="매수 타이밍", icon=":material/monitoring:", url_path="timing"),
    st.Page(render_timing_cards_page, title="종목 카드", icon=":material/grid_view:", url_path="cards"),
    st.Page(render_dividend_page, title="배당 분석", icon=":material/payments:", url_path="dividends"),
])
st.html(STYLE)
nav.run()
