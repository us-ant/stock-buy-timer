import streamlit as st
import pandas as pd
import yfinance as yf
import fear_and_greed
from datetime import datetime

st.set_page_config(
    page_title="매수 타이밍 도우미",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------------
# 나스닥 대형주 후보 50개
# 나중에 네가 원하면 여기만 교체하면 됨
# -----------------------------------
WATCHLIST = [
    ("애플", "AAPL"),
    ("마이크로소프트", "MSFT"),
    ("엔비디아", "NVDA"),
    ("아마존", "AMZN"),
    ("알파벳 A", "GOOGL"),
    ("알파벳 C", "GOOG"),
    ("메타", "META"),
    ("브로드컴", "AVGO"),
    ("테슬라", "TSLA"),
    ("코스트코", "COST"),
    ("넷플릭스", "NFLX"),
    ("ASML", "ASML"),
    ("T-모바일", "TMUS"),
    ("시스코", "CSCO"),
    ("펩시코", "PEP"),
    ("아스트라제네카", "AZN"),
    ("AMD", "AMD"),
    ("린데", "LIN"),
    ("인튜이티브 서지컬", "ISRG"),
    ("어도비", "ADBE"),
    ("인튜이트", "INTU"),
    ("퀄컴", "QCOM"),
    ("텍사스 인스트루먼트", "TXN"),
    ("암젠", "AMGN"),
    ("부킹홀딩스", "BKNG"),
    ("컴캐스트", "CMCSA"),
    ("어플라이드 머티리얼즈", "AMAT"),
    ("길리어드", "GILD"),
    ("아날로그 디바이시스", "ADI"),
    ("마이크론", "MU"),
    ("오토데스크", "ADSK"),
    ("KLA", "KLAC"),
    ("램리서치", "LRCX"),
    ("팔로알토 네트웍스", "PANW"),
    ("메리어트", "MAR"),
    ("PDD", "PDD"),
    ("컨스텔레이션 에너지", "CEG"),
    ("스타벅스", "SBUX"),
    ("시놉시스", "SNPS"),
    ("크라우드스트라이크", "CRWD"),
    ("캐던스", "CDNS"),
    ("리제네론", "REGN"),
    ("메르카도리브레", "MELI"),
    ("모더나", "MRNA"),
    ("인텔", "INTC"),
    ("오라일리 오토모티브", "ORLY"),
    ("신타스", "CTAS"),
    ("덱스컴", "DXCM"),
    ("코파트", "CPRT"),
    ("에어비앤비", "ABNB"),
]

COVID_START = "2020-02-19"
COVID_END = "2020-03-24"  # 03-23 포함되게 end는 하루 뒤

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

def calc_upside(current_price, target_price):
    if current_price in (None, 0) or target_price in (None, 0):
        return None
    return round((target_price - current_price) / current_price * 100, 1)

def pandemic_gap(current_drop, pandemic_drop):
    if current_drop is None or pandemic_drop is None:
        return None
    if pd.isna(current_drop) or pd.isna(pandemic_drop):
        return None
    return round(pandemic_drop - current_drop, 1)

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

def pandemic_progress(current_drop, pandemic_drop):
    if current_drop is None or pandemic_drop in (None, 0):
        return None
    if pd.isna(current_drop) or pd.isna(pandemic_drop):
        return None
    return round(min((current_drop / pandemic_drop) * 100, 100), 1)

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

def fmt_billions(x):
    if x is None or pd.isna(x):
        return "-"
    return f"${x:,.1f}B"

# -----------------------------------
# Fear & Greed
# -----------------------------------
@st.cache_data(ttl=1800)
def load_fear_and_greed():
    try:
        raw = fear_and_greed.get()

        if isinstance(raw, dict):
            value = raw.get("value")
            label = raw.get("description") or raw.get("label") or raw.get("rating")
            updated = raw.get("last_update") or raw.get("updated") or "-"
        elif isinstance(raw, (tuple, list)):
            value = raw[0] if len(raw) > 0 else None
            label = raw[1] if len(raw) > 1 else "-"
            updated = raw[2] if len(raw) > 2 else "-"
        else:
            value, label, updated = None, "불러오기 실패", "-"
        return {"value": value, "label": label, "updated": str(updated)}
    except Exception:
        return {"value": None, "label": "불러오기 실패", "updated": "-"}

# -----------------------------------
# 데이터 로드
# -----------------------------------
@st.cache_data(ttl=1800)
def load_market_data(watchlist):
    ticker_list = [ticker for _, ticker in watchlist]
    name_map = {ticker: name for name, ticker in watchlist}

    rows = []

    # 최근 1년 데이터
    hist_1y = yf.download(
        tickers=ticker_list,
        period="1y",
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=True,
    )

    # 팬데믹 구간 데이터
    hist_covid = yf.download(
        tickers=ticker_list,
        start=COVID_START,
        end=COVID_END,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=True,
    )

    for ticker in ticker_list:
        company_name = name_map[ticker]

        try:
            # 최근 1년 가격 데이터
            close_1y = hist_1y["Close"][ticker].dropna()
            high_1y = hist_1y["High"][ticker].dropna()

            current_price = safe_round(close_1y.iloc[-1]) if not close_1y.empty else None
            fifty_two_week_high = safe_round(high_1y.max()) if not high_1y.empty else None

            # 팬데믹 하락폭 계산
            covid_close = hist_covid["Close"][ticker].dropna()
            pandemic_drop = None
            if not covid_close.empty:
                covid_peak = covid_close.max()
                covid_bottom = covid_close.min()
                if covid_peak not in (None, 0):
                    pandemic_drop = round((covid_peak - covid_bottom) / covid_peak * 100, 1)

            tk = yf.Ticker(ticker)

            market_cap = None
            target_mean = None

            try:
                fi = tk.fast_info
                market_cap = fi.get("market_cap")
            except Exception:
                pass

            if market_cap is None:
                try:
                    info = tk.info
                    market_cap = info.get("marketCap")
                except Exception:
                    pass

            try:
                analyst_targets = tk.analyst_price_targets
                if isinstance(analyst_targets, dict):
                    target_mean = analyst_targets.get("mean")
            except Exception:
                pass

            current_drop_pct = calc_drop_pct(current_price, fifty_two_week_high)
            gap_to_pandemic = pandemic_gap(current_drop_pct, pandemic_drop)
            pandemic_reach = pandemic_progress(current_drop_pct, pandemic_drop)

            row = {
                "기업명": company_name,
                "티커": ticker,
                "시가총액($B)": safe_round(market_cap / 1_000_000_000, 1) if market_cap else None,
                "현재가": current_price,
                "52주 최고가": fifty_two_week_high,
                "현재 하락률(%)": current_drop_pct,
                "하락 상태": drop_band(current_drop_pct),
                "팬데믹 하락 기준(%)": pandemic_drop,
                "팬데믹 달성률(%)": pandemic_reach,
                "팬데믹까지 남은 폭(%p)": gap_to_pandemic,
                "팬데믹 근접도": proximity_label(gap_to_pandemic),
                "목표가(평균)": safe_round(target_mean),
                "목표가 대비 상승여력(%)": calc_upside(current_price, safe_round(target_mean)),
                "30% 하락 가격": safe_round(fifty_two_week_high * 0.70) if fifty_two_week_high else None,
                "35% 하락 가격": safe_round(fifty_two_week_high * 0.65) if fifty_two_week_high else None,
                "40% 하락 가격": safe_round(fifty_two_week_high * 0.60) if fifty_two_week_high else None,
                "45% 하락 가격": safe_round(fifty_two_week_high * 0.55) if fifty_two_week_high else None,
                "50% 하락 가격": safe_round(fifty_two_week_high * 0.50) if fifty_two_week_high else None,
            }
            rows.append(row)

        except Exception as e:
            rows.append({
                "기업명": company_name,
                "티커": ticker,
                "시가총액($B)": None,
                "현재가": None,
                "52주 최고가": None,
                "현재 하락률(%)": None,
                "하락 상태": "에러",
                "팬데믹 하락 기준(%)": None,
                "팬데믹 달성률(%)": None,
                "팬데믹까지 남은 폭(%p)": None,
                "팬데믹 근접도": "에러",
                "목표가(평균)": None,
                "목표가 대비 상승여력(%)": None,
                "30% 하락 가격": None,
                "35% 하락 가격": None,
                "40% 하락 가격": None,
                "45% 하락 가격": None,
                "50% 하락 가격": None,
                "에러": str(e),
            })

    df = pd.DataFrame(rows)

    if "시가총액($B)" in df.columns:
        df = df.sort_values(by="시가총액($B)", ascending=False, na_position="last").reset_index(drop=True)

    df.insert(0, "순위", range(1, len(df) + 1))
    return df

# -----------------------------------
# 화면
# -----------------------------------
st.title("매수 타이밍 도우미")

with st.sidebar:
    st.header("설정")
    top_n = st.selectbox("표시 개수", [30, 50], index=0)
    show_only_near = st.checkbox("팬데믹 근접 종목만 보기", value=False)
    if st.button("새로고침"):
        st.cache_data.clear()
        st.rerun()

fg = load_fear_and_greed()
df = load_market_data(WATCHLIST)

if df.empty:
    st.error("데이터를 불러오지 못했습니다.")
    st.stop()

work_df = df.copy()

if show_only_near:
    work_df = work_df[work_df["팬데믹 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"])]

work_df = work_df.head(top_n)

avg_drop = safe_round(work_df["현재 하락률(%)"].dropna().mean(), 1)
near_count = int(work_df["팬데믹 근접도"].isin(["🔴 도달/초과", "🟠 매우 근접", "🟡 근접"]).sum())

c1, c2, c3, c4 = st.columns(4)

with c1:
    fg_value = fg["value"] if fg["value"] is not None else "-"
    st.metric("Fear & Greed", fg_value, fg["label"])

with c2:
    st.metric("조회 종목 수", len(work_df))

with c3:
    st.metric("평균 하락률", f"{avg_drop}%" if avg_drop is not None else "-")

with c4:
    st.metric("근접 종목 수", near_count)

st.caption(f"Fear & Greed 업데이트: {fg['updated']}")
st.caption(f"마지막 새로고침: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

st.divider()

table_columns = [
    "순위",
    "기업명",
    "티커",
    "시가총액($B)",
    "현재가",
    "52주 최고가",
    "현재 하락률(%)",
    "하락 상태",
    "팬데믹 하락 기준(%)",
    "팬데믹 달성률(%)",
    "팬데믹까지 남은 폭(%p)",
    "팬데믹 근접도",
    "목표가(평균)",
    "목표가 대비 상승여력(%)",
    "30% 하락 가격",
    "35% 하락 가격",
    "40% 하락 가격",
    "45% 하락 가격",
    "50% 하락 가격",
]

st.subheader("종목 테이블")
st.dataframe(
    work_df[table_columns],
    use_container_width=True,
    hide_index=True,
    column_config={
        "순위": st.column_config.NumberColumn("순위", format="%d"),
        "시가총액($B)": st.column_config.NumberColumn("시가총액($B)", format="$%.1fB"),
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
        "목표가(평균)": st.column_config.NumberColumn("목표가(평균)", format="$%.2f"),
        "목표가 대비 상승여력(%)": st.column_config.NumberColumn("상승여력", format="%.1f%%"),
        "30% 하락 가격": st.column_config.NumberColumn("30%", format="$%.2f"),
        "35% 하락 가격": st.column_config.NumberColumn("35%", format="$%.2f"),
        "40% 하락 가격": st.column_config.NumberColumn("40%", format="$%.2f"),
        "45% 하락 가격": st.column_config.NumberColumn("45%", format="$%.2f"),
        "50% 하락 가격": st.column_config.NumberColumn("50%", format="$%.2f"),
    },
)

st.divider()

if work_df.empty:
    st.warning("조건에 맞는 종목이 없습니다.")
    st.stop()

ticker_list = work_df["티커"].dropna().tolist()
selected_ticker = st.selectbox("종목 선택", ticker_list)

selected = work_df[work_df["티커"] == selected_ticker].iloc[0]

left, right = st.columns([1, 1])

with left:
    st.subheader(f"{selected['기업명']} 상세")
    st.write(f"**순위:** {selected['순위']}")
    st.write(f"**티커:** {selected['티커']}")
    st.write(f"**시가총액:** {fmt_billions(selected['시가총액($B)'])}")
    st.write(f"**현재가:** {fmt_money(selected['현재가'])}")
    st.write(f"**52주 최고가:** {fmt_money(selected['52주 최고가'])}")
    st.write(f"**현재 하락률:** {fmt_pct(selected['현재 하락률(%)'])}")
    st.write(f"**하락 상태:** {selected['하락 상태']}")
    st.write(f"**팬데믹 하락 기준:** {fmt_pct(selected['팬데믹 하락 기준(%)'])}")
    st.write(f"**팬데믹 달성률:** {fmt_pct(selected['팬데믹 달성률(%)'])}")
    st.write(f"**팬데믹까지 남은 폭:** {fmt_pct_point(selected['팬데믹까지 남은 폭(%p)'])}")
    st.write(f"**팬데믹 근접도:** {selected['팬데믹 근접도']}")
    st.write(f"**목표가(평균):** {fmt_money(selected['목표가(평균)'])}")
    st.write(f"**목표가 대비 상승여력:** {fmt_pct(selected['목표가 대비 상승여력(%)'])}")

with right:
    st.subheader("가격 구간")
    price_df = pd.DataFrame({
        "구간": ["30%", "35%", "40%", "45%", "50%"],
        "가격": [
            fmt_money(selected["30% 하락 가격"]),
            fmt_money(selected["35% 하락 가격"]),
            fmt_money(selected["40% 하락 가격"]),
            fmt_money(selected["45% 하락 가격"]),
            fmt_money(selected["50% 하락 가격"]),
        ]
    })
    st.dataframe(price_df, use_container_width=True, hide_index=True)