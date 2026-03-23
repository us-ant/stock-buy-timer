import json
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="매수 타이밍 도우미",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------
# 나스닥/대형주 후보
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

COVID_START = "2020-02-19"
COVID_END = "2020-03-24"  # 03-23 포함
GFC_START = "2007-10-09"
GFC_END = "2009-03-10"    # 2009-03-09 포함
FRANKFURTER_BASE = "https://api.frankfurter.dev/v1"
FX_TICKERS = ["KRW=X", "USDKRW=X"]  # fallback용


# -----------------------------------
# 유틸 함수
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
    return f"{x:.1f}%"


def fmt_pct_point(x):
    if x is None or pd.isna(x):
        return "-"
    return f"{x:.1f}%p"


def fmt_won(x):
    if x is None or pd.isna(x):
        return "-"
    return f"₩{x:,.2f}"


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


def format_iso_datetime(ts):
    if not ts:
        return "-"
    try:
        ts_str = str(ts).replace("Z", "+00:00")
        dt = datetime.fromisoformat(ts_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(ts)



def format_dt_any(value):
    if value is None or value == "":
        return None
    try:
        if isinstance(value, (int, float)):
            # 초/밀리초 모두 허용
            if value > 1_000_000_000_000:
                value = value / 1000
            return datetime.utcfromtimestamp(value)
        text = str(value).strip().replace("Z", "+00:00")
        return datetime.fromisoformat(text)
    except Exception:
        return None


def find_first_numeric(obj, keys=None):
    if isinstance(obj, dict):
        if keys:
            for key in keys:
                if key in obj and isinstance(obj[key], (int, float)):
                    return float(obj[key])
        for value in obj.values():
            result = find_first_numeric(value, keys=keys)
            if result is not None:
                return result
    elif isinstance(obj, list):
        for item in obj:
            result = find_first_numeric(item, keys=keys)
            if result is not None:
                return result
    return None


def find_first_text(obj, keys=None):
    if isinstance(obj, dict):
        if keys:
            for key in keys:
                if key in obj and isinstance(obj[key], str) and obj[key].strip():
                    return obj[key]
        for value in obj.values():
            result = find_first_text(value, keys=keys)
            if result:
                return result
    elif isinstance(obj, list):
        for item in obj:
            result = find_first_text(item, keys=keys)
            if result:
                return result
    return None


def extract_close_series(hist):
    if hist is None or len(hist) == 0:
        return pd.Series(dtype="float64")
    try:
        close = hist["Close"]
        if isinstance(close, pd.DataFrame):
            # 단일 컬럼이면 첫 컬럼 사용
            if close.shape[1] >= 1:
                close = close.iloc[:, 0]
        return pd.to_numeric(close, errors="coerce").dropna()
    except Exception:
        return pd.Series(dtype="float64")

def get_hist_series(hist_df, field, ticker):
    try:
        field_data = hist_df[field]
        if isinstance(field_data, pd.DataFrame):
            return field_data[ticker].dropna()
        return field_data.dropna()
    except Exception:
        return pd.Series(dtype="float64")


def calc_crisis_drop(hist_df, ticker):
    close_series = get_hist_series(hist_df, "Close", ticker)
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
    # 1) 공개 환율 API 우선 사용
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

    # 2) yfinance fallback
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
            close_1y = get_hist_series(hist_1y, "Close", ticker)
            high_1y = get_hist_series(hist_1y, "High", ticker)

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


# -----------------------------------
# 화면
# -----------------------------------
st.title("매수 타이밍 도우미")
st.caption("팬데믹/금융위기 기준은 각 기간 안에서 시계열 기준 최대 낙폭(max drawdown)으로 계산했습니다.")
st.caption("외부 링크는 목표가/Forecast 페이지로 바로 가는 링크만 남겼습니다.")

with st.sidebar:
    st.header("설정")
    top_n = st.selectbox("표시 개수", [30, 50], index=0)
    show_only_near = st.checkbox("팬데믹 근접 종목만 보기", value=False)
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
    )
    if st.button("새로고침"):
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
selected_label = st.selectbox("종목 선택", ticker_options)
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
