import json
import re
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="투자 도우미 · V5.24",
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
    {"name": "The Coca-Cola Co.", "ticker": "KO", "yf_ticker": "KO", "sector": "Consumer Staples", "years": 64},
    {"name": "Colgate-Palmolive Co.", "ticker": "CL", "yf_ticker": "CL", "sector": "Consumer Staples", "years": 63},
    {"name": "Dover Corp.", "ticker": "DOV", "yf_ticker": "DOV", "sector": "Industrials", "years": 71},
    {"name": "Emerson Electric Co.", "ticker": "EMR", "yf_ticker": "EMR", "sector": "Industrials", "years": 69},
    {"name": "Genuine Parts Co.", "ticker": "GPC", "yf_ticker": "GPC", "sector": "Consumer Discretionary", "years": 70},
    {"name": "Johnson & Johnson", "ticker": "JNJ", "yf_ticker": "JNJ", "sector": "Health Care", "years": 64},
    {"name": "The Procter & Gamble Co.", "ticker": "PG", "yf_ticker": "PG", "sector": "Consumer Staples", "years": 70},
    {"name": "Nordson Corp.", "ticker": "NDSN", "yf_ticker": "NDSN", "sector": "Industrials", "years": 63},
    {"name": "Stanley Black & Decker, Inc.", "ticker": "SWK", "yf_ticker": "SWK", "sector": "Industrials", "years": 59},
    {"name": "Hormel Foods Corp.", "ticker": "HRL", "yf_ticker": "HRL", "sector": "Consumer Staples", "years": 61},
    {"name": "Becton, Dickinson and Co.", "ticker": "BDX", "yf_ticker": "BDX", "sector": "Health Care", "years": 55},
    {"name": "Illinois Tool Works Inc.", "ticker": "ITW", "yf_ticker": "ITW", "sector": "Industrials", "years": 56},
    {"name": "PPG Industries, Inc.", "ticker": "PPG", "yf_ticker": "PPG", "sector": "Materials", "years": 55},
    {"name": "Target Corp.", "ticker": "TGT", "yf_ticker": "TGT", "sector": "Consumer Staples", "years": 55},
    {"name": "W.W. Grainger, Inc.", "ticker": "GWW", "yf_ticker": "GWW", "sector": "Industrials", "years": 55},
    {"name": "Abbott Laboratories", "ticker": "ABT", "yf_ticker": "ABT", "sector": "Health Care", "years": 54},
    {"name": "AbbVie Inc.", "ticker": "ABBV", "yf_ticker": "ABBV", "sector": "Health Care", "years": 54},
    {"name": "Federal Realty Investment Trust", "ticker": "FRT", "yf_ticker": "FRT", "sector": "Real Estate", "years": 59},
    {"name": "Kimberly-Clark Corp.", "ticker": "KMB", "yf_ticker": "KMB", "sector": "Consumer Staples", "years": 54},
    {"name": "PepsiCo, Inc.", "ticker": "PEP", "yf_ticker": "PEP", "sector": "Consumer Staples", "years": 54},
    {"name": "Nucor Corp.", "ticker": "NUE", "yf_ticker": "NUE", "sector": "Materials", "years": 53},
    {"name": "S&P Global Inc.", "ticker": "SPGI", "yf_ticker": "SPGI", "sector": "Financials", "years": 53},
    {"name": "Archer-Daniels-Midland Co.", "ticker": "ADM", "yf_ticker": "ADM", "sector": "Consumer Staples", "years": 53},
    {"name": "Automatic Data Processing, Inc.", "ticker": "ADP", "yf_ticker": "ADP", "sector": "Industrials", "years": 52},
    {"name": "Consolidated Edison, Inc.", "ticker": "ED", "yf_ticker": "ED", "sector": "Utilities", "years": 52},
    {"name": "Lowe's Companies, Inc.", "ticker": "LOW", "yf_ticker": "LOW", "sector": "Consumer Discretionary", "years": 54},
    {"name": "The Clorox Co.", "ticker": "CLX", "yf_ticker": "CLX", "sector": "Consumer Staples", "years": 49},
    {"name": "McDonald's Corp.", "ticker": "MCD", "yf_ticker": "MCD", "sector": "Consumer Discretionary", "years": 50},
    {"name": "Pentair plc", "ticker": "PNR", "yf_ticker": "PNR", "sector": "Industrials", "years": 50},
    {"name": "Walmart Inc.", "ticker": "WMT", "yf_ticker": "WMT", "sector": "Consumer Staples", "years": 53},
    {"name": "Medtronic plc", "ticker": "MDT", "yf_ticker": "MDT", "sector": "Health Care", "years": 49},
    {"name": "The Sherwin-Williams Co.", "ticker": "SHW", "yf_ticker": "SHW", "sector": "Materials", "years": 49},
    {"name": "Sysco Corp.", "ticker": "SYY", "yf_ticker": "SYY", "sector": "Consumer Staples", "years": 57},
    {"name": "Franklin Resources, Inc.", "ticker": "BEN", "yf_ticker": "BEN", "sector": "Financials", "years": 46},
    {"name": "Aflac Inc.", "ticker": "AFL", "yf_ticker": "AFL", "sector": "Financials", "years": 43},
    {"name": "Air Products and Chemicals, Inc.", "ticker": "APD", "yf_ticker": "APD", "sector": "Materials", "years": 44},
    {"name": "Cincinnati Financial Corp.", "ticker": "CINF", "yf_ticker": "CINF", "sector": "Financials", "years": 65},
    {"name": "Exxon Mobil Corp.", "ticker": "XOM", "yf_ticker": "XOM", "sector": "Energy", "years": 45},
    {"name": "Amcor plc", "ticker": "AMCR", "yf_ticker": "AMCR", "sector": "Materials", "years": 42},
    {"name": "Brown-Forman Corp.", "ticker": "BF.B", "yf_ticker": "BF-B", "sector": "Consumer Staples", "years": 43},
    {"name": "Cintas Corp.", "ticker": "CTAS", "yf_ticker": "CTAS", "sector": "Industrials", "years": 45},
    {"name": "Ecolab Inc.", "ticker": "ECL", "yf_ticker": "ECL", "sector": "Materials", "years": 40},
    {"name": "McCormick & Co., Inc.", "ticker": "MKC", "yf_ticker": "MKC", "sector": "Consumer Staples", "years": 41},
    {"name": "T. Rowe Price Group, Inc.", "ticker": "TROW", "yf_ticker": "TROW", "sector": "Financials", "years": 40},
    {"name": "Atmos Energy Corp.", "ticker": "ATO", "yf_ticker": "ATO", "sector": "Utilities", "years": 44},
    {"name": "Cardinal Health, Inc.", "ticker": "CAH", "yf_ticker": "CAH", "sector": "Health Care", "years": 38},
    {"name": "Chevron Corp.", "ticker": "CVX", "yf_ticker": "CVX", "sector": "Energy", "years": 39},
    {"name": "General Dynamics Corp.", "ticker": "GD", "yf_ticker": "GD", "sector": "Industrials", "years": 35},
    {"name": "A. O. Smith Corp.", "ticker": "AOS", "yf_ticker": "AOS", "sector": "Industrials", "years": 33},
    {"name": "Linde plc", "ticker": "LIN", "yf_ticker": "LIN", "sector": "Materials", "years": 33},
    {"name": "Roper Technologies, Inc.", "ticker": "ROP", "yf_ticker": "ROP", "sector": "Information Technology", "years": 34},
    {"name": "West Pharmaceutical Services, Inc.", "ticker": "WST", "yf_ticker": "WST", "sector": "Health Care", "years": 34},
    {"name": "Brown & Brown, Inc.", "ticker": "BRO", "yf_ticker": "BRO", "sector": "Financials", "years": 33},
    {"name": "Caterpillar Inc.", "ticker": "CAT", "yf_ticker": "CAT", "sector": "Industrials", "years": 33},
    {"name": "Chubb Limited", "ticker": "CB", "yf_ticker": "CB", "sector": "Financials", "years": 34},
    {"name": "Albemarle Corp.", "ticker": "ALB", "yf_ticker": "ALB", "sector": "Materials", "years": 31},
    {"name": "Essex Property Trust, Inc.", "ticker": "ESS", "yf_ticker": "ESS", "sector": "Real Estate", "years": 31},
    {"name": "Expeditors International of Washington, Inc.", "ticker": "EXPD", "yf_ticker": "EXPD", "sector": "Industrials", "years": 31},
    {"name": "Realty Income Corp.", "ticker": "O", "yf_ticker": "O", "sector": "Real Estate", "years": 32},
    {"name": "International Business Machines Corp.", "ticker": "IBM", "yf_ticker": "IBM", "sector": "Information Technology", "years": 30},
    {"name": "NextEra Energy, Inc.", "ticker": "NEE", "yf_ticker": "NEE", "sector": "Utilities", "years": 30},
    {"name": "Church & Dwight Co., Inc.", "ticker": "CHD", "yf_ticker": "CHD", "sector": "Consumer Staples", "years": 30},
    {"name": "C.H. Robinson Worldwide, Inc.", "ticker": "CHRW", "yf_ticker": "CHRW", "sector": "Industrials", "years": 28},
    {"name": "The J.M. Smucker Co.", "ticker": "SJM", "yf_ticker": "SJM", "sector": "Consumer Staples", "years": 30},
    {"name": "Fastenal Co.", "ticker": "FAST", "yf_ticker": "FAST", "sector": "Industrials", "years": 27},
    {"name": "Erie Indemnity Co.", "ticker": "ERIE", "yf_ticker": "ERIE", "sector": "Financials", "years": 36},
    {"name": "Eversource Energy", "ticker": "ES", "yf_ticker": "ES", "sector": "Utilities", "years": 26},
    {"name": "FactSet Research Systems Inc.", "ticker": "FDS", "yf_ticker": "FDS", "sector": "Financials", "years": 26},
]

# KVUE stopped trading on 2026-11-02 (Kimberly-Clark 8-K).
DIV_NAMES514={
    **KOREAN_NAMES,
    "CL":"콜게이트", "DOV":"도버", "EMR":"에머슨", "GPC":"제뉴인 파츠", "NDSN":"노드슨",
    "SWK":"스탠리 블랙앤데커", "BDX":"벡톤 디킨슨", "ITW":"일리노이 툴 웍스", "PPG":"PPG 인더스트리스",
    "TGT":"타깃", "GWW":"그레인저", "FRT":"페더럴 리얼티", "KMB":"킴벌리클라크", "NUE":"뉴코",
    "SPGI":"S&P 글로벌", "ADM":"아처 대니얼스", "ADP":"오토매틱 데이터", "ED":"콘 에디슨",
    "CLX":"클로락스", "PNR":"펜테어", "MDT":"메드트로닉", "SHW":"셔윈 윌리엄스", "SYY":"시스코 식품",
    "BEN":"프랭클린 리소시스", "AFL":"애플랙", "APD":"에어 프로덕츠", "CINF":"신시내티 파이낸셜", "AMCR":"앰코",
    "BF.B":"브라운 포먼", "CTAS":"신타스", "ECL":"에코랩", "MKC":"맥코믹", "TROW":"티 로우 프라이스",
    "ATO":"애트모스 에너지", "CAH":"카디널 헬스", "GD":"제너럴 다이내믹스", "AOS":"A.O. 스미스",
    "ROP":"로퍼 테크놀로지스", "WST":"웨스트 파마", "BRO":"브라운 앤 브라운", "CB":"처브", "ALB":"앨버말",
    "ESS":"에섹스 프로퍼티", "EXPD":"익스피다이터스", "O":"리얼티인컴", "CHD":"처치 앤 드와이트",
    "CHRW":"C.H. 로빈슨", "SJM":"J.M. 스머커", "FAST":"패스널", "ERIE":"이리 인뎀니티",
    "ES":"에버소스 에너지", "FDS":"팩트셋"
}
SECTOR514={"Consumer Staples":"필수소비재","Consumer Discretionary":"경기소비재","Health Care":"헬스케어",
    "Financials":"금융","Real Estate":"부동산","Information Technology":"정보기술","Utilities":"유틸리티",
    "Materials":"소재","Industrials":"산업재","Energy":"에너지"}


# Growth basket: completed years only. Annual ex-date totals through 2025.
GROWTH515=[
    {"ticker":sym,"yf_ticker":sym,"name":name,"sector":sector,"years":years}
    for sym,name,sector,years in [
    ("TXN","Texas Instruments","Information Technology",22),
    ("MSFT","Microsoft","Information Technology",20),
    ("V","Visa","Financials",17),
    ("HD","The Home Depot","Consumer Discretionary",16),
    ("JPM","JPMorgan Chase","Financials",15),
    ("SBUX","Starbucks","Consumer Discretionary",15),
    ("MA","Mastercard","Financials",14),
    ("AAPL","Apple","Information Technology",13),
    ("MDLZ","Mondelez International","Consumer Staples",11)]]
NEW515={r["ticker"] for r in GROWTH515}
ALL515=DIVIDEND_ARISTOCRATS+GROWTH515

# A concise description, familiar examples and optional alternative search terms.
PROFILES515={
"KO":("탄산음료와 스포츠음료의 원액을 만들고 브랜드를 운영해요.","코카콜라 · 스프라이트 · 환타","Coca-Cola Sprite Fanta"),
"CL":("치약과 비누, 반려동물 사료를 만들어요.","콜게이트 치약 · 팜올리브 · 힐스 사료"),
"DOV":("주유소와 생산 공장에서 사용하는 장비를 만들어요.","주유기 · 산업용 펌프 · 제품 인쇄기"),
"EMR":("공장에서 압력과 온도를 재고 생산 공정을 제어하는 장비를 공급해요.","로즈마운트 센서 · 피셔 밸브"),
"GPC":("정비소와 공장에 교체용 부품을 유통해요.","NAPA 자동차 부품 · 모션 산업용 베어링"),
"JNJ":("의약품과 수술용 의료기기를 개발해요.","다잘렉스 · 에티콘 봉합사"),
"PG":("세탁과 위생, 면도에 쓰는 생활용품을 만들어요.","다우니 · 팸퍼스 · 질레트","Downy Pampers Gillette"),
"NDSN":("공장에서 접착제나 코팅액을 정밀하게 바르는 장비를 만들어요.","반도체용 디스펜서 · 포장재 접착 장비"),
"SWK":("건설 현장과 가정에서 쓰는 공구를 만들어요.","디월트 · 스탠리 · 블랙앤데커","DeWalt"),
"HRL":("통조림 햄부터 땅콩버터와 견과류까지 만드는 미국 식품회사예요.","스팸 · 스키피 땅콩버터 · 플랜터스 견과류","SPAM Skippy Planters 호멜푸즈"),
"BDX":("병원에서 투약과 검체 채취에 쓰는 의료기기를 만들어요.","BD 주사기 · 주삿바늘"),
"ITW":("공장과 상업용 주방에서 쓰는 전문 장비를 만들어요.","밀러 용접기 · 호바트 주방 장비"),
"PPG":("차량과 항공기, 공장 제품 표면을 보호하는 도료를 만들어요.","자동차 보수용 페인트 · 항공기 코팅제"),
"TGT":("미국에서 생활용품과 식료품을 판매하는 대형 할인점이에요.","타깃 매장 · 굿앤게더 식품","타겟"),
"GWW":("공장과 건물의 유지보수에 필요한 물품을 공급해요.","작업용 장갑 · 공구 · 공조 필터"),
"ABT":("혈당 측정기와 진단 장비, 영양식을 만들어요.","프리스타일 리브레 · 엔슈어"),
"ABBV":("자가면역 질환 치료제와 미용·치료용 의약품을 개발해요.","스카이리치 · 린버크 · 보톡스","Botox"),
"FRT":("미국의 상업 시설과 복합 건물을 보유하고 임대료를 받아요.","쇼핑센터 · 상가와 주택이 함께 있는 복합단지"),
"KMB":("가정에서 매일 쓰는 위생용품과 생활용품을 만들어요.","크리넥스 · 하기스","Kleenex Huggies 킴벌리"),
"PEP":("음료와 감자칩, 시리얼을 함께 판매하는 식품회사예요.","펩시콜라 · 레이즈 · 도리토스 · 게토레이","Pepsi Lay's Doritos Gatorade 펩시코"),
"NUE":("주로 전기로에서 고철을 녹여 철강 제품을 만들어요.","철근 · 강판 · 건축용 형강"),
"SPGI":("기업의 신용도를 평가하고 금융시장 지수와 데이터를 제공해요.","S&P 500 지수 · S&P 신용등급","에스앤피"),
"ADM":("콩과 옥수수 같은 농산물을 매입해 식품·사료 원료로 가공해요.","대두유 · 사료용 대두박 · 옥수수 감미료"),
"ADP":("기업의 급여 계산과 인사 관리를 대신 처리해요.","급여 지급 서비스 · ADP 워크포스 나우"),
"ED":("뉴욕 일대의 가정과 사업장에 에너지를 공급해요.","전력망 · 도시가스 · 지역 증기 공급"),
"LOW":("집을 고치거나 꾸미는 데 필요한 자재와 공구를 파는 매장이에요.","로우스 매장 · 코발트 공구"),
"CLX":("청소와 소독에 쓰는 생활용품을 만들어요.","클로락스 표백제 · 소독 티슈"),
"MCD":("햄버거 매장을 직접 운영하거나 가맹점에 브랜드와 매장을 제공해요.","빅맥 · 맥너겟 · 맥카페","Big Mac 맥날"),
"PNR":("물을 정화하고 순환시키는 장비를 만들어요.","수영장 펌프 · 정수 필터"),
"WMT":("대형 할인점과 회원제 창고형 매장을 운영해요.","월마트 · 샘스클럽","Sam's Club"),
"MDT":("심장 질환과 수술에 쓰는 의료기기를 만들어요.","심박조율기 · 인공 심장판막"),
"SHW":("건축물과 산업 제품에 쓰는 페인트를 제조하고 판매해요.","셔윈윌리엄스 페인트 · 발스파"),
"SYY":("식당과 호텔, 병원에 식자재를 대량으로 공급해요.","육류 · 신선 채소 · 냉동 식품"),
"BEN":("개인과 기관의 투자금을 펀드로 운용해요.","프랭클린 템플턴 · 뮤추얼펀드"),
"AFL":("미국과 일본에서 질병이나 사고 때 보험금을 지급하는 상품을 팔아요.","암보험 · 상해 보장 보험"),
"APD":("반도체 공장과 정유 시설 등에 산업용 가스를 공급해요.","수소 · 질소 · 산소"),
"CINF":("미국의 기업과 가정에 손해보험을 제공해요.","사업장 재산보험 · 자동차보험"),
"XOM":("원유와 천연가스를 생산하고 연료와 윤활유로 가공해요.","엑슨 주유소 · 모빌원 엔진오일","Mobil 1"),
"AMCR":("식품과 의약품을 보관하고 운반하는 포장재를 만들어요.","음료용 플라스틱 병 · 식품 포장 필름"),
"BF.B":("위스키와 테킬라 같은 증류주를 만들어요.","잭 다니엘스 · 우드포드 리저브","Jack Daniel's BF-B"),
"CTAS":("기업에 근무복을 빌려주고 정기적으로 세탁해 줘요.","작업복 대여 · 현관 매트 관리"),
"ECL":("호텔과 식당의 위생 관리, 공장의 물 처리를 도와요.","업소용 세제 · 산업용 수처리제"),
"MKC":("가정과 식품회사에서 쓰는 향신료와 소스를 만들어요.","맥코믹 후추 · 프렌치스 머스터드"),
"TROW":("개인과 연기금의 자산을 주식·채권 등에 투자해 운용해요.","은퇴 시점에 맞춘 펀드 · 주식형 펀드"),
"ATO":("미국 여러 주에서 도시가스 배관망을 운영해요.","가정용 천연가스 공급 · 가스 운송"),
"CAH":("병원과 약국에 의약품과 의료용품을 유통해요.","처방약 도매 · 수술용 소모품"),
"CVX":("원유와 천연가스를 생산하고 연료를 정제해 판매해요.","셰브론 · 텍사코 · 칼텍스"),
"GD":("업무용 항공기와 군용 차량, 함정을 만들어요.","걸프스트림 전용기 · 에이브럼스 전차"),
"AOS":("가정과 상업 시설에서 쓰는 온수 장비를 만들어요.","전기 온수기 · 가스 온수기 · 보일러"),
"LIN":("반도체와 의료 현장에 필요한 고순도 가스를 공급해요.","고순도 질소 · 아르곤 · 의료용 산소"),
"ROP":("보험사와 엔지니어링 회사 등 특정 업종에 맞춘 소프트웨어를 공급해요.","버타포어 보험 업무 관리 · 델텍 프로젝트 관리"),
"WST":("주사제와 백신을 안전하게 보관할 수 있도록 용기 부품을 만들어요.","약병 고무마개 · 주사기용 밀봉 부품"),
"BRO":("기업과 개인이 필요한 보험을 찾고 계약하도록 중개해요.","기업보험 중개 · 직원 복지보험 설계"),
"CAT":("건설·광산장비와 데이터센터용 발전기, 산업용 엔진을 만들고 정비해요.","CAT 굴착기 · 광산 트럭 · 가스 발전기"),
"CB":("기업과 개인을 대상으로 손해보험을 제공해요.","기업 배상책임보험 · 주택보험"),
"ALB":("배터리와 산업 소재에 필요한 화학 원료를 생산해요.","수산화리튬 · 탄산리튬 · 브롬 화합물"),
"ESS":("미국 서부 지역의 아파트를 보유하고 임대해요.","캘리포니아와 시애틀 일대 임대주택"),
"EXPD":("기업의 해외 화물 운송과 통관을 주선해요.","항공 화물 · 해상 운송 · 통관 대행"),
"O":("상업용 부동산을 매입해 기업에 장기로 임대해요.","편의점 · 대형 매장 · 물류시설 임대","리얼티 인컴"),
"IBM":("기업용 컴퓨터와 소프트웨어를 공급하고 전산 시스템 구축을 도와요.","IBM Z 대형 컴퓨터 · 레드햇"),
"NEE":("미국 가정에 전기를 공급하고 대규모 발전소를 운영해요.","플로리다 전력 공급 · 풍력·태양광 발전"),
"CHD":("세탁과 청소, 구강 관리에 쓰는 생활용품을 만들어요.","암앤해머 베이킹소다 · 옥시클린","Arm & Hammer OxiClean"),
"CHRW":("화주와 운송업체를 연결해 기업의 물류를 관리해요.","트럭 화물 중개 · 국제 운송"),
"SJM":("커피와 잼, 간식류를 만드는 식품회사예요.","폴저스 커피 · 지프 땅콩버터 · 스머커스 잼","Folgers Jif"),
"FAST":("공장과 건설 현장에 조립 부품과 소모품을 공급해요.","볼트 · 너트 · 작업용 안전용품"),
"ERIE":("이리 보험 그룹의 계약과 영업을 관리하고 수수료를 받아요.","자동차·주택보험 계약 관리"),
"ES":("미국 북동부에서 가정과 사업장에 에너지를 공급해요.","송전선·배전망 운영 · 도시가스 공급"),
"FDS":("투자회사와 금융기관에 분석용 데이터와 프로그램을 제공해요.","팩트셋 단말기 · 포트폴리오 분석"),
"TXN":("전압을 조절하고 센서 신호를 처리하는 반도체를 만들어요.","전력 관리 칩 · 아날로그 반도체 · 공학용 계산기"),
"MSFT":("업무용 소프트웨어와 기업용 클라우드를 제공해요.","윈도우 · 엑셀 · 애저 · 엑스박스","Windows Excel Azure Xbox 마소"),
"AAPL":("스마트폰과 컴퓨터를 만들고 디지털 서비스를 운영해요.","아이폰 · 맥북 · 에어팟 · 앱스토어","iPhone MacBook AirPods"),
"JPM":("개인에게 은행 서비스를 제공하고 기업의 자금 조달을 도와요.","체이스 은행 · J.P.모건 투자은행","제이피모건 JP모건 Chase"),
"V":("카드를 쓸 때 가맹점과 은행 사이에서 결제 정보를 전달해요.","비자 결제망 · 비자 다이렉트"),
"MA":("은행과 가맹점을 연결하는 글로벌 카드 결제망을 운영해요.","마스터카드 결제망 · 마스터카드 센드"),
"HD":("집을 짓거나 수리할 때 쓰는 자재와 장비를 파는 대형 매장이에요.","홈디포 매장 · 허스키 공구"),
"SBUX":("커피 전문점을 운영하고 원두와 음료를 판매해요.","카페 라테 · 프라푸치노 · 콜드 브루","스벅 라떼 Frappuccino"),
"MDLZ":("초콜릿과 쿠키, 크래커를 만드는 글로벌 간식 회사예요.","오레오 · 리츠 크래커 · 캐드버리","Oreo Ritz Cadbury 몬델레즈"),
"YUM":("치킨과 멕시코식 패스트푸드 등 외식 프랜차이즈를 운영해요.","타코벨 · KFC · 해빗 버거 앤 그릴","얌브랜즈 얌브랜드 Yum! Brands Taco Bell"),
"GIS":("시리얼과 간식, 반려동물 사료를 만들고 북미 밖에서 하겐다즈를 운영해요.","하겐다즈 · 치리오스 · 블루 버팔로","제너럴밀스 General Mills Haagen Dazs Häagen-Dazs"),
}
PROFILES515.update({
"GOOGL":("인터넷 검색과 영상 플랫폼, 클라우드 서비스를 운영해요.","구글 검색 · 유튜브 · 안드로이드","Google YouTube"),
"NVDA":("인공지능 연산과 게임 그래픽에 쓰는 반도체를 설계해요.","지포스 · 데이터센터 GPU · CUDA","GeForce 엔비디아"),
"AMZN":("온라인 쇼핑몰과 클라우드 서비스를 운영해요.","아마존닷컴 · AWS · 프라임 비디오"),
"AVGO":("데이터센터 통신용 반도체와 기업용 소프트웨어를 공급해요.","네트워크 스위치 칩 · VM웨어"),
"META":("사람들이 소통하고 사진과 영상을 공유하는 플랫폼을 운영해요.","인스타그램 · 페이스북 · 왓츠앱","Instagram Facebook"),
"TSLA":("전기차와 에너지 저장 장치를 만들어요.","모델 3 · 모델 Y · 메가팩"),
"BRK-B":("보험, 철도, 전력 등 여러 사업을 보유한 지주회사예요.","가이코 자동차보험 · BNSF 철도"),
"LLY":("당뇨병과 비만 등을 치료하는 의약품을 개발해요.","마운자로 · 젭바운드"),
"MU":("컴퓨터와 데이터센터에 들어가는 메모리 반도체를 만들어요.","D램 · 낸드플래시 · HBM"),
"AMD":("PC와 서버에 들어가는 프로세서와 그래픽 칩을 설계해요.","라이젠 · 에픽 · 라데온"),
"CSCO":("기업과 통신사의 전산망에 필요한 장비를 공급해요.","네트워크 스위치 · 라우터 · 웹엑스"),
"PLTR":("여러 곳에 흩어진 데이터를 연결해 기업과 정부의 의사결정을 도와요.","파운드리 · 고담 · AIP"),
"COST":("회원제로 창고형 할인 매장을 운영해요.","코스트코 · 커클랜드 시그니처"),
"PANW":("기업의 네트워크와 클라우드를 보호하는 보안 제품을 판매해요.","방화벽 · 프리즈마 · 코텍스"),
"ORCL":("기업 데이터를 저장하고 관리하는 소프트웨어와 클라우드를 제공해요.","오라클 데이터베이스 · OCI"),
"GE":("항공기 엔진을 개발하고 정비 서비스를 제공해요.","GE90 · GE9X 항공기 엔진"),
"MRK":("암 치료제와 백신 등을 개발하는 미국 제약회사예요.","키트루다 · 가다실"),
"BAC":("개인과 기업에 은행·투자 서비스를 제공해요.","뱅크오브아메리카 · 메릴"),
"UNH":("미국에서 건강보험과 의료 서비스를 제공해요.","유나이티드헬스케어 · 옵텀"),
"INTC":("컴퓨터용 프로세서를 설계하고 반도체를 생산해요.","코어 울트라 · 제온"),
"PM":("담배와 니코틴 제품을 제조·유통해요.","아이코스 · 진(ZYN)"),
"ANET":("클라우드 데이터센터에서 쓰는 통신 장비를 만들어요.","이더넷 스위치 · EOS 운영체제"),
"RTX":("항공기 엔진과 방위산업 장비를 생산해요.","프랫앤휘트니 엔진 · 레이시온 방공 장비"),
"TMO":("연구소와 제약회사에 분석 장비와 시약을 공급해요.","질량분석기 · 전자현미경 · 실험용 시약"),
"MS":("기업의 투자 유치와 개인의 자산 관리를 도와요.","투자은행 서비스 · 이트레이드"),
"AMAT":("반도체 웨이퍼에 막을 쌓거나 이온을 주입하는 장비를 만들어요.","에피택시 장비 · 이온 주입기"),
"AMGN":("면역 질환과 골다공증 등을 치료하는 바이오 의약품을 만들어요.","엔브렐 · 프롤리아"),
"NFLX":("월 구독료를 받고 영화와 드라마를 제공해요.","넷플릭스 스트리밍 · 오리지널 시리즈"),
"CRWD":("기업의 컴퓨터와 서버에서 보안 위협을 탐지해요.","팰컨 보안 플랫폼"),
"LRCX":("반도체 회로를 가공하고 세정하는 장비를 만들어요.","식각 장비 · 증착 장비 · 세정 장비"),
"GS":("기업의 자금 조달과 인수합병, 기관의 자산 운용을 도와요.","기업공개 주관 · 인수합병 자문"),
"WFC":("미국 개인과 기업에 예금·대출 서비스를 제공해요.","주택담보대출 · 신용카드"),
"DELL":("기업과 개인에게 컴퓨터와 서버를 판매해요.","파워엣지 서버 · 에일리언웨어 PC"),
"DIS":("영상 콘텐츠를 제작하고 테마파크와 스트리밍 서비스를 운영해요.","디즈니랜드 · 디즈니플러스"),
"NKE":("운동화와 스포츠 의류를 디자인하고 판매해요.","에어맥스 · 조던 · 컨버스"),
"LULU":("요가와 러닝을 위한 기능성 운동복을 판매해요.","얼라인 레깅스 · 스쿠바 후디"),
})
DIV_NAMES514.update({"YUM":"얌브랜즈","GIS":"제너럴밀스"})

def profile515(ticker):
    p=PROFILES515.get(ticker)
    if not p:
        return
    badges="".join(f"<span>{escape(item)}</span>" for item in p[1].split(" · "))
    st.html("""<style>.biz515{line-height:1.6;font-size:15px;margin:0 0 4px;word-break:keep-all}
        .biz515 div{display:flex;gap:5px 6px;align-items:center;flex-wrap:wrap;margin-top:6px}
        .biz515 span{font-size:13px;background:#0daca816;border:1px solid #16b8ad42;border-radius:8px;padding:2px 9px}
        .biz515 small{opacity:.8;font-size:13px;margin-right:3px}</style>"""
        +f'<section class="biz515">{escape(p[0])}<div><small>대표 예시</small>{badges}</div></section>')


def norm515(x):
    return re.sub(r"[\s.!·_&-]+","",str(x).casefold())


def match515(t,query,*names):
    term=norm515(query)
    if not term:
        return not query.strip()
    words=(t,DIV_NAMES514.get(t,""),*names,*PROFILES515.get(t,())[1:])
    return any(term in norm515(w) for w in words)


def brand_help515(query,group,sectors):
    if not norm515(query):
        return False
    for t in ("YUM","GIS"):
        if len(norm515(query))>=2 and match515(t,query):
            st.markdown(f"**{DIV_NAMES514[t]} ({t})** · 브랜드 검색 결과")
            profile515(t)
            st.caption("회사 소개만 제공해요. 연속 인상 10년 이상 비교 목록에는 포함되지 않아요.")
            url={"YUM":"https://investors.yum.com/CorporateProfile/","GIS":"https://www.generalmills.com/our-food/brands/haagen-dazs"}[t]
            st.markdown(f"[공식 브랜드 소개 ↗]({url})")
            return True
    if any(match515(r["ticker"],query,r["name"]) for r in ALL515) and (group!="전체" or sectors):
        def reset_filters():
            st.session_state.divgroup514="전체"
            st.session_state.divsec514=[]
        st.button("현재 필터 밖의 기업도 검색하기",on_click=reset_filters)
        return True
    return False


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
# A window ending at D includes the ex-dates in (D - 1 year, D].
def periods514(close, divs, dates):
    windows=pd.DatetimeIndex(dates)
    start=windows-pd.DateOffset(years=1)
    valid=divs[divs>0].sort_index()
    cumulative=valid.cumsum()
    if valid.empty:
        return pd.Series(float("nan"),index=windows),pd.Series(0,index=windows)
    def total(at):
        return cumulative.reindex(at,method="ffill",fill_value=0.).to_numpy()
    n=valid.index.searchsorted(windows,side="right")-valid.index.searchsorted(start,side="right")
    totals=pd.Series(total(windows)-total(start),index=windows).round(7)
    # Don't interpret a partial initial calendar year as a full trailing dividend.
    months=close.groupby(close.index.to_period("M")).size()
    full=months.reindex(pd.period_range(months.index.min(),months.index.max(),freq="M"),fill_value=0)
    counts=full.rolling(13,min_periods=13).min().reindex(windows.to_period("M")).to_numpy()
    ok=(start>=close.index[0]) & (counts>0) & (n>0)
    return totals.where(ok),pd.Series(n,index=windows)


def stats514(close,divs):
    close=close[close>0].dropna().sort_index()
    close=close[~close.index.duplicated(keep="last")]
    if close.empty:
        return {},pd.DataFrame(columns=["TTM 배당률(%)"]),pd.DataFrame()
    now=close.index[-1]
    divs=divs.loc[:now].dropna()
    divs=divs[divs>0].sort_index()
    month=close.index.to_period("M")
    ends=close[month<month[-1]].groupby(month[month<month[-1]]).tail(1)
    ends=ends[(ends.index.to_period("M")>=month[-1]-60) & (ends.index.day>=24)]
    dates=[now,now-pd.DateOffset(years=5),now-pd.DateOffset(years=1)]
    amounts,n=periods514(close,divs,dates)
    dps,base,prev=map(number56,amounts)
    old_n,new_n=int(n.iloc[1]),int(n.iloc[0])
    growth=100*((dps/base)**.2-1) if base and dps else None
    change=100*(dps/prev-1) if prev and dps else None
    price=float(close.iloc[-1])
    current=percent56(dps,price)
    totals,_=periods514(close,divs,ends.index)
    series=(100*totals/ends).dropna()
    hist=pd.DataFrame({"TTM 배당률(%)":series,"종가":ends,"주당배당":totals}).dropna()
    ok=len(series)==60
    avg=float(series.mean()) if ok else None
    gap=current-avg if current is not None and ok else None
    pos=None
    if gap is not None:
        diff=(series-current).round(6)
        pos=float(((diff<0).sum()+.5*(diff==0).sum())*100/len(series))
    row={"현재가":price,"연간 배당금(TTM,$)":dps,"현재 배당률(%)":current,
         "5년 평균 배당률(%)":avg,"배당률 갭(%p)":gap,"배당 주기":infer_payout_frequency(divs),
         "최근 배당월":divs.index[-1].strftime("%Y-%m-%d") if len(divs) else "—",
         "기준일":now.date().isoformat(),"_yield_rank":pos,"5년 성장률":growth,"전년비":change,
         "과거 횟수":old_n,"최근 횟수":new_n,"5년 전 배당":base,
         "5년 최저":float(series.min()) if ok else None,"5년 최고":float(series.max()) if ok else None}
    annual=[]
    for year in range(now.year-5,now.year):
        part=close[close.index.year==year]
        money=divs[divs.index.year==year]
        complete=len(part) and part.index[0].dayofyear<=8 and part.index[-1].month==12 and part.index[-1].day>=24 and part.index.month.nunique()==12
        p=float(part.iloc[-1]) if complete else None
        d=float(money.sum()) if complete and len(money) else None
        annual.append({"연도":str(year),"연간 배당금($)":d,"연말 종가($)":p,"연말 기준 배당률(%)":percent56(d,p)})
    return row,hist,pd.DataFrame(annual)


def points514(row):
    pos=number56(row.get("_yield_rank"))
    growth=number56(row.get("5년 성장률"))
    if pos is None or growth is None:
        return None
    return (pos*.60,min(10,max(0,growth))*2.5,min(50,row["연속 배당성장 연수"])*.3)


def target514(dps,goal):
    return dps*100/goal if dps and goal>0 else None


@st.cache_data(ttl=3600,show_spinner=False,max_entries=90)
def eps514(symbol):
    try:
        info=yf.Ticker(symbol).get_info()
        if info.get("financialCurrency","USD")!="USD" or info.get("currency","USD")!="USD":
            return None
        eps=number56(info.get("trailingEps"))
        if eps is not None:
            return eps
    except Exception:
        pass
    # An unsuccessful lookup is cached briefly by the wrapper only.
    raise ValueError("EPS 조회 지연")


@st.cache_data(ttl=180,show_spinner=False,max_entries=90)
def payout_eps514(symbol):
    try:
        return eps514(symbol)
    except Exception:
        return None


@st.cache_data(ttl=3600,show_spinner=False,max_entries=10)
def fetch_div514(symbols,window):
    prices=yf.download(tickers=list(symbols),period="7y",interval="1d",auto_adjust=False,
                       progress=False,actions=True,threads=4,timeout=10)
    if prices.empty or "Dividends" not in prices or "Close" not in prices:
        raise ValueError("가격 또는 배당 데이터 없음")
    return prices


@st.cache_data(ttl=3600,show_spinner=False,max_entries=10)
def load_dividend_data(dividend_list,window=0):
    symbols=tuple(r["yf_ticker"] for r in dividend_list)
    df=fetch_div514(symbols,window)
    rows,hist,annual,meta=[],{},{},{}
    for item in dividend_list:
        t,sym=item["ticker"],item["yf_ticker"]
        meta[t]=item
        try:
            data,hist[t],annual[t]=stats514(get_hist_series(df,"Close",sym),get_hist_series(df,"Dividends",sym))
        except (ValueError,KeyError,TypeError,IndexError,ArithmeticError):
            data,hist[t],annual[t]={},pd.DataFrame(),pd.DataFrame()
        row=dict.fromkeys(["현재가","연간 배당금(TTM,$)","현재 배당률(%)","5년 평균 배당률(%)",
                           "배당률 갭(%p)","_yield_rank","5년 성장률","5년 최저","5년 최고","기준일","전년비"])
        row.update({"기업명":item["name"],"티커":t,"야후티커":sym,"섹터":item["sector"],
                    "연속 배당성장 연수":item["years"],**data})
        points=points514(row)
        row["배당 매력 점수"]=round(sum(points)) if points else None
        rows.append(row)
    return pd.DataFrame(rows),hist,annual,meta


def clear514():
    st.session_state.pop("recovered514",None)
    load_dividend_data.clear()
    fetch_div514.clear()
    eps514.clear()
    payout_eps514.clear()


def dataset514(group="25년 이상"):
    # Keep the original basket warm when the shorter history group is opened.
    batches=([GROWTH515] if group=="10~24년" else
             [DIVIDEND_ARISTOCRATS,GROWTH515] if group=="전체" else [DIVIDEND_ARISTOCRATS])
    parts=[]
    with st.spinner("배당과 주가 이력을 확인하고 있어요…"):
        for batch in batches:
            try:
                parts.append(combine514(load_dividend_data(batch)))
            except Exception:
                st.warning(f"{len(batch)}개 기업의 배당 데이터를 받지 못했어요. 잠시 뒤 다시 조회해 주세요.")
    if not parts:
        st.button("다시 조회",key="retry514",on_click=clear514)
        st.stop()
    if len(parts)==1:
        return parts[0]
    a,b=parts
    return pd.concat([a[0],b[0]],ignore_index=True),a[1]|b[1],a[2]|b[2],a[3]|b[3]


def save_retry514(sub):
    frame,hist,annual,_=sub
    recovered=st.session_state.setdefault("recovered514",{})
    for r in frame.dropna(subset=["현재 배당률(%)"]).to_dict("records"):
        t=r["티커"]
        recovered[t]=(time.monotonic(),r,hist[t],annual[t])


def combine514(data):
    df,hist,annual,meta=data
    saved=st.session_state.get("recovered514",{})
    for idx in df.index[df["현재 배당률(%)"].isna()]:
        t=df.at[idx,"티커"]
        if t in saved:
            when,r,h,a=saved[t]
            if 0<=time.monotonic()-when<3600:
                for k,v in r.items():
                    df.at[idx,k]=v
                hist[t],annual[t]=h,a
    return df,hist,annual,meta



# Monthly data are supplied by Python. Pointer events stay in the browser.
chart514=st.components.v2.component("dividend_band_515",
    html="""<div class="wrap"><div class="legend"><span><i></i>배당률</span><span><i></i>가운데 50%</span><span><i></i>5년 평균</span>
    <button type="button" class="toggle" aria-pressed="true">주가</button></div>
    <div class="read" aria-live="polite"></div><div class="plot" tabindex="0" role="group" aria-label="배당률과 주가 추이. 좌우 방향키로 월별 수치 확인"></div></div>""",
    css="""
    :host{display:block}
    .wrap{font:inherit;border:1px solid #8999a741;border-radius:16px;padding:15px 16px 9px;container-type:inline-size}
    .legend,.legend span,.read{display:flex;align-items:center;flex-wrap:wrap}
    .legend{gap:14px;font-size:13px}
    .legend i{height:3px;width:16px;background:#12af9f;display:inline-block;margin-right:6px;border-radius:2px}
    .legend span:nth-child(2) i{height:11px;background:#788ed04f}
    .legend span:nth-child(3) i{background:none;border-top:2px dashed #da983c;height:0}
    .toggle{margin-left:auto;font:inherit;color:inherit;border-radius:16px;padding:5px 11px;border:1px solid #8594ad55;background:transparent;cursor:pointer}
    .toggle[aria-pressed=true]{background:#8394ed22;border-color:#8394ed88}
    .toggle:before{content:'＋ ';color:inherit}.toggle[aria-pressed=true]:before{content:'✓ ';color:#8797f4}
    .read{font-size:14px;gap:4px 15px;margin:9px 0;font-variant-numeric:tabular-nums}
    .read b{color:light-dark(#08776d,#4ddacc);font-size:18px}
    .read strong{color:light-dark(#485cba,#adbbff)}
    .plot{touch-action:pan-y;cursor:crosshair;border-radius:6px;outline-offset:4px}
    svg{width:100%;display:block;overflow:visible}
    text{font:12px system-ui;fill:currentColor}
    @container(max-width:470px){.legend{font-size:12px;gap:8px}.read{font-size:12px;gap:3px 8px}.read b{font-size:15px}.legend i{width:12px;margin-right:4px}text{font-size:11px}.toggle{padding:5px 8px}}
    @container(max-width:315px){.read{display:grid;grid-template-columns:1fr 1fr}.legend{gap:6px}.legend i{width:8px}}
    """,
    js=r"""export default function({parentElement,data}){
      const root=parentElement.querySelector('.wrap'),box=root.querySelector('.plot'),out=root.querySelector('.read'),toggle=root.querySelector('.toggle');
      const {points:p,avg,q1,q3}=data,n=p.length-1,ys=p.map(d=>d[1]),prices=p.map(d=>d[2]);
      let active=n,left=50,dx=1,withPrice=true,coords=[];
      try{withPrice=sessionStorage.getItem('showPrice515')!=='off'}catch{}
      function show(i){
        active=Math.max(0,Math.min(n,i));
        const [day,v,price,dps]=p[active],el=box.querySelector('svg');
        out.innerHTML='<span>'+day+'</span><b>'+v.toFixed(2)+'%</b><strong>주가 $'+price.toFixed(2)+'</strong><span>연 배당 $'+dps.toFixed(2)+'</span>';
        if(!el)return;
        const [x,y,z]=coords[active];
        el.querySelector('.cursor').setAttribute('transform','translate('+x+' 0)');
        el.querySelector('.focus').setAttribute('cy',y);
        if(withPrice)el.querySelector('.focusPrice').setAttribute('cy',z);
      }
      function draw(){
        toggle.setAttribute('aria-pressed',String(withPrice));
        toggle.title=withPrice?'주가 차트 숨기기':'주가 차트 보기';
        const w=box.clientWidth;if(!w)return;
        const small=w<500,b=small?151:193,top=12,end=w-8,pt=b+29,pb=pt+(small?72:95),last=withPrice?pb:b,h=last+27;
        dx=(end-left)/n;
        const low=Math.min(...ys),high=Math.max(...ys),pad=Math.max((high-low)*.13,.08),lo=Math.max(low-pad,0),hi=high+pad;
        const min=Math.min(...prices),max=Math.max(...prices),margin=Math.max((max-min)*.08,.1),pl=Math.max(0,min-margin),ph=max+margin;
        const x=i=>left+i*dx,y=v=>top+(hi-v)*(b-top)/(hi-lo),z=v=>pt+(ph-v)*(pb-pt)/(ph-pl);
        coords=ys.map((v,i)=>[x(i),y(v),z(prices[i])]);
        const line=coords.map(([a,b])=>a+','+b).join(' '),priceLine=coords.map(([a,,c])=>a+','+c).join(' ');
        let svg='<svg width="'+w+'" height="'+h+'" aria-hidden="true"><defs><linearGradient id="shade514" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#10b9a3" stop-opacity=".30"/><stop offset="100%" stop-color="#10b9a3" stop-opacity=".015"/></linearGradient></defs>';
        function axis(v,label){svg+='<path d="M'+left+' '+v+'H'+end+'" stroke="currentColor" opacity=".12"/><text x="'+(left-6)+'" y="'+(v+4)+'" text-anchor="end" opacity=".8">'+label+'</text>'}
        for(let i=0;i<5;i++){const v=lo+i*(hi-lo)/4;axis(y(v),v.toFixed(2)+'%')}
        if(withPrice){
          for(let i=0;i<3;i++){const v=pl+i*(ph-pl)/2;axis(z(v),'$'+v.toFixed(ph-pl<3?2:0))}
          svg+='<polyline class="priceLine" points="'+priceLine+'" fill="none" stroke="#8797f4" stroke-width="2.1" stroke-linejoin="round"/>';
        }
        const ticks=w<480?[0,Math.floor(n*.5),n]:[0,12,24,36,48,n];
        for(const i of ticks)svg+='<text x="'+x(i)+'" y="'+(h-5)+'" text-anchor="'+(i===0?'start':i===n?'end':'middle')+'" opacity=".8">'+(i===n?'최근':p[i][0].slice(0,7))+'</text>';
        svg+='<rect x="'+left+'" y="'+y(q3)+'" width="'+(end-left)+'" height="'+Math.max(y(q1)-y(q3),1)+'" fill="#788ed0" opacity=".21"/>';
        svg+='<polygon fill="url(#shade514)" points="'+left+','+b+' '+line+' '+end+','+b+'"/>';
        svg+='<path stroke="#da983c" stroke-width="1.7" stroke-dasharray="5 5" d="M'+left+' '+y(avg)+'H'+end+'"/>';
        svg+='<polyline class="yieldLine" points="'+line+'" fill="none" stroke="#10b3a3" stroke-width="2.5" stroke-linejoin="round"/>';
        svg+='<g class="cursor"><path stroke="currentColor" opacity=".38" stroke-dasharray="3 2" d="M0 '+top+'V'+last+'"/><circle class="focus" r="4.5" fill="#0d9687" stroke="#fff" stroke-width="1.6"/>';
        if(withPrice)svg+='<circle class="focusPrice" r="4.5" fill="#7788ed" stroke="#fff" stroke-width="1.6"/>';
        box.innerHTML=svg+'</g></svg>';show(active);
      }
      toggle.onclick=()=>{withPrice=!withPrice;try{sessionStorage.setItem('showPrice515',withPrice?'on':'off')}catch{}draw()};
      box.onpointermove=box.onpointerdown=e=>show(Math.round((e.clientX-box.getBoundingClientRect().left-left)/dx));
      box.onpointerleave=e=>{if(e.pointerType==='mouse')show(n)};
      box.onkeydown=e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();show(e.key==='Home'?0:e.key==='End'?n:active+(e.key==='ArrowLeft'?-1:1))}};
      const ro=new ResizeObserver(draw);ro.observe(box);draw();return ()=>ro.disconnect()
    }""")

# Same display bands for both 100-point scales. The two formulas stay independent.
def band516(value):
    """Text colors for dark and light backgrounds, respectively."""
    n=number56(value)
    if n is None:
        return ("#929ba8","#626d7a")
    if n>=75:
        return ("#74cbb1","#166855")
    if n>=60:
        return ("#9ebae1","#355e92")
    if n>=40:
        return ("#d5b783","#825813")
    return ("#d89b9e","#973f4b")


def ink517(value):
    dark,light=band516(value)
    return light if st.context.theme.type=="light" else dark


def styled516(frame,key):
    # Streamlit's canvas grid supports text color but not all CSS font rules.
    light=st.context.theme.type=="light"
    def ink(value):
        return "color:"+band516(value)[int(light)]+";" if number56(value) is not None else ""
    try:
        return frame.style.map(ink,subset=[key])
    except (AttributeError,ImportError):
        return frame


def legend516():
    labels=[(75,"75점 이상"),(60,"60~74"),(40,"40~59"),(0,"40 미만"),(None,"보류")]
    cells="".join(f'<span><i style="background:{ink517(v)}"></i>{label}</span>' for v,label in labels)
    st.html("""<style>
    .legend517{display:flex;align-items:center;gap:6px clamp(9px,2vw,17px);flex-wrap:wrap;font-size:12px;line-height:1.6}
    .legend517 span{display:inline-flex;gap:5px;align-items:center}
    .legend517 i{height:6px;width:6px;border-radius:50%}
    .legend517 span{color:color-mix(in srgb,currentColor 78%,transparent)}
    </style>"""+f'<div class="legend517">{cells}</div>')


def read_line516(symbol):
    # Called by the paced background worker too. No Streamlit runtime is required.
    seed=HISTORY516.get(symbol)
    record=None
    if seed:
        record=(LINE_START516,LINE_DAY516,seed)
    if re.fullmatch(r"[A-Z0-9.-]{1,12}",symbol):
        try:
            start,day,values=json.loads((SNAPSHOT_PATH.parent/("trend_"+symbol+".json")).read_text(encoding="utf-8"))
            if (len(values)==60 and all(positive59(v) for v in values)
                and 0<=age59(day)<=7 and (not record or day>=record[1])
                and 60<=age59(start)-age59(day)<=115):
                record=(start,day,list(map(float,values)))
        except (OSError,ValueError,TypeError,AttributeError):
            pass
    return record if record and 0<=age59(record[1])<=7 else None


def capture516(symbol,frame):
    close=frame["Close"].dropna().sort_index().tail(60)
    if len(close)!=60 or not all(positive59(n) for n in close) or close.index.has_duplicates:
        return None
    start=close.index[0].date().isoformat()
    day=close.index[-1].date().isoformat()
    if not 0<=age59(day)<=7 or (close.index[-1]-close.index[0]).days>115:
        return None
    record=(start,day,[round(float(n),4) for n in close])
    if re.fullmatch(r"[A-Z0-9.-]{1,12}",symbol):
        try:
            persist_snapshot(SNAPSHOT_PATH.parent/("trend_"+symbol+".json"),record)
        except OSError:
            pass
    return record


def fresh_line516(symbol):
    try:
        d=yf.Ticker(symbol).history(period="4mo",auto_adjust=False,actions=False,timeout=5)
        return capture516(symbol,d)
    except Exception:
        return None


@st.cache_data(ttl=900,show_spinner=False,max_entries=140)
def trend516(symbol,day):
    line=read_line516(symbol)
    if not line or (day and line[1]<day) or age59(line[1])>3:
        fresh=fresh_line516(symbol)
        if fresh and (not line or fresh[1]>=line[1]):
            return fresh
    return line


def chart516(data):
    symbol=data["ticker"]
    line=trend516(symbol,data.get("when"))
    if not line or (data.get("split") and data["split"]>line[1]):
        st.caption("최근 60거래일 주가 자료가 부족해요.")
        return
    start,day,prices=line
    change=100*(prices[-1]/prices[0]-1)
    color="#10b09b" if change>=0 else "#8299ee"
    st.html(f"""<style>
    .trend516{{border:1px solid #8495a742;border-radius:14px;padding:13px 16px;margin-top:2px;container-type:inline-size}}
    .trend516 .trow{{display:flex;align-items:center;justify-content:space-between;gap:5px;flex-wrap:wrap;font-size:14px}}
    .trend516 img{{display:block;width:100%;height:86px;object-fit:fill;margin:8px 0}}
    .trend516 .tdates{{font-size:12px;opacity:.84;font-variant-numeric:tabular-nums}}
    @container(max-width:420px){{.trend516 img{{height:68px}}.trend516 .trow{{font-size:13px}}.trend516 .tdates{{font-size:11px}}}}
    </style><div class="trend516"><div class="trow"><b>{escape(symbol)} · 최근 60거래일</b>
    <strong style="color:{color}">{change:+.2f}%</strong></div>
    {spark(prices,color)}
    <div class="trow tdates"><span>{start}　${prices[0]:,.2f}</span><span>{day}　${prices[-1]:,.2f}</span></div></div>""")


def stats_strip514(cells,score=None,highlight=False):
    cards=""
    for i,(label,value) in enumerate(cells):
        primary=highlight and i==0
        style=f'color:{ink517(score)};font-weight:700' if primary else ''
        body=escape(value)
        if primary and body.endswith(" / 100"):
            body=body[:-6]+'<span class="denom517"> / 100</span>'
        attr=' class="divscore517"' if primary else ''
        cards+=f'<div{attr}><small>{escape(label)}</small><b style="{style}">{body}</b></div>'
    st.html("""<style>.stats514{container-type:inline-size}.stats514>section{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
        .stats514 section div{padding:12px 14px;border-radius:12px;background:#8593ab0f;border:1px solid #8999a73b}
        .stats514 b{display:block;font-size:clamp(18px,3cqi,25px);line-height:1.4;font-variant-numeric:tabular-nums}
        .stats514 small{font-size:13px;opacity:.84}.stats514 section div:first-child:not(.divscore517){background:#0fb6a716;border-color:#0fb6a75a}
        .stats514 .denom517{font-size:14px;font-weight:400;color:var(--text-color,inherit);opacity:.68}
        @container(max-width:590px){.stats514>section{grid-template-columns:1fr 1fr;gap:6px}.stats514 section div{padding:8px 12px}}
        </style><div class="stats514"><section>"""+cards+"</section></div>")


def draw514(t,row,hist):
    y=number56(row["현재 배당률(%)"])
    position=number56(row["_yield_rank"])
    stats_strip514([("현재 배당률",fmt_pct(y)),("5년 월말 평균",fmt_pct(row["5년 평균 배당률(%)"])),
                    ("5년 월말 최저",fmt_pct(row["5년 최저"])),("5년 월말 최고",fmt_pct(row["5년 최고"]))])
    if position is None:
        st.info(f"유효한 월말 배당률이 {len(hist)}개예요. 최근 배당률과 60개월 내역이 있어야 비교할 수 있어요.")
        return
    series=hist["TTM 배당률(%)"]
    gap=y-float(series.mean())
    q1,q3=map(float,series.quantile([.25,.75]))
    if abs(gap)<.005:
        st.markdown("현재 배당률은 **5년 평균과 같아요**.")
    else:
        st.markdown(f"현재 배당률은 5년 평균보다 **{abs(gap):.2f}%p {'높아요' if gap>0 else '낮아요'}**.")
    points=[[idx.strftime("%Y-%m-%d"),float(v),float(p),float(d)] for idx,v,p,d in hist.itertuples(name=None)]
    points.append([row["기준일"],y,float(row["현재가"]),float(row["연간 배당금(TTM,$)"])])
    chart514(key="band514_"+t,data={"points":points,"avg":float(series.mean()),"q1":q1,"q3":q3})
    st.caption(f"파란 띠는 월말 배당률의 가운데 50% 구간({q1:.2f}~{q3:.2f}%)이에요. 차트를 누르면 같은 달의 배당률과 주가가 표시돼요. 연 배당은 직전 12개월 합계예요.")



SCORING514="""- **배당률 60점** · 과거 월말보다 현재 배당률이 높은 달마다 1점, 같은 달은 0.5점을 더해요.
- **배당 성장 25점** · 현재와 5년 전의 직전 12개월 주당 배당금으로 연평균 성장률을 구해요. 0% 이하는 0점이고 10% 이상은 25점이에요.
- **인상 연수 15점** · 1년당 0.3점으로 50년 이상은 15점이에요.
- 월말 60개나 성장률이 부족하면 점수를 보류해요. 점수는 이 앱의 비교 기준이며 배당성향과 감액 위험은 따로 확인하세요.
- 배당은 배당락일 기준이며 특별배당이 포함될 수 있어요. 지급 시점이 바뀌면 12개월 합계와 성장률이 달라질 수 있어요."""


def dividend_detail510(selected_ticker=None,data=None):
    if selected_ticker is None:
        st.page_link(DIV_PAGE,label="배당 분석 목록")
        selected_ticker=st.query_params.get("ticker","")
        data=dataset514("10~24년" if selected_ticker in NEW515 else "25년 이상")
    df,yield_history_map,yearly_table_map,meta_map=data
    if selected_ticker not in meta_map:
        st.info("목록에서 기업을 선택하세요.")
        return
    selected=df.set_index("티커",drop=False).loc[selected_ticker]
    selected_meta=meta_map[selected_ticker]
    selected_links=build_dividend_links(selected_ticker,selected_meta["yf_ticker"],selected_meta["name"])
    title=DIV_NAMES514.get(selected_ticker,selected["기업명"])
    years=int(selected["연속 배당성장 연수"])
    st.subheader(f"{title} ({selected_ticker})")
    profile515(selected_ticker)
    if selected_ticker == "BRO":
        peer_line57(selected_ticker)
    special_eps518(selected_ticker)
    price=number56(selected["현재가"])
    y=number56(selected["현재 배당률(%)"])
    dps=number56(selected["연간 배당금(TTM,$)"])
    if not y or not dps:
        st.info("배당 또는 주가 내역이 부족해 비교와 평가를 보류했어요.")
        st.link_button("배당 내역 확인",selected_links["Yahoo Finance"])
        return
    basis=" (2025년 기준)" if selected_ticker in NEW515 else ""
    st.caption(f'{selected["기준일"]} · 주가 {fmt_money(price)} · 연속 인상 {years}년{basis} · {SECTOR514.get(selected["섹터"],selected["섹터"])}')
    draw514(selected_ticker,selected,yield_history_map[selected_ticker])
    growth=number56(selected["5년 성장률"])
    score=number56(selected["배당 매력 점수"])
    eps=payout_eps514(selected["야후티커"])
    payout=percent56(dps,eps)
    stats_strip514([("배당 매력점수",f"{score:.0f} / 100" if score is not None else "보류"),
        ("5년 연평균 성장률",fmt_pct(growth)),("연 배당금 / 주",fmt_money(dps)),
        ("배당성향",fmt_pct(payout) if payout is not None else "적자·무이익" if eps is not None else "자료 부족")],score,True)
    if payout is not None and payout>100:
        st.warning("최근 12개월 주당 배당금이 주당순이익보다 커요. 일회성 손익과 현금흐름도 확인하세요.")
    if selected["섹터"]=="Real Estate":
        st.caption("리츠는 감가상각 영향이 커서 EPS 기준 배당성향만으로 지급 여력을 판단하기 어려워요.")
    if number56(selected["전년비"]) is not None and selected["전년비"]<-.01:
        st.caption(f'최근 12개월 배당 합계가 전년 동기보다 {abs(selected["전년비"]):.1f}% 줄었어요. 지급 횟수와 특별배당 여부도 확인하세요.')
    with st.expander("점수 근거와 배당성향"):
        pts=points514(selected)
        if pts:
            st.markdown(f"**배당률 {pts[0]:.1f}점** · 성장률 {pts[1]:.1f}점 · 인상 연수 {pts[2]:.1f}점")
        st.markdown(SCORING514)
        if growth is not None:
            st.write(f'5년 전 연 배당 {fmt_money(selected["5년 전 배당"])} ({int(selected["과거 횟수"])}회) → 최근 {fmt_money(dps)} ({int(selected["최근 횟수"])}회)')
        st.write(f"배당성향은 최근 12개월 주당 배당금 {fmt_money(dps)}을 최근 공시 기준 12개월 EPS {fmt_money(eps)}로 나눠요. 두 기간의 종료일은 다를 수 있어요.")
        if eps is None:
            st.caption("EPS를 조회하지 못했어요. 배당성향은 보류했어요.")
        st.caption(f'{selected["기업명"]} · {selected["배당 주기"]} · 최근 배당락일 {selected["최근 배당월"]}')
    st.markdown("#### 원하는 배당률에 해당하는 가격")
    goal=st.number_input("목표 배당률 (%)",min_value=.1,max_value=100.,value=4.,step=.25,key="goal514_"+selected_ticker)
    target=target514(dps,goal)
    stats_strip514([(f"목표 {goal:.2f}%",fmt_money(target)),*((f"배당률 {v}%",fmt_money(target514(dps,v))) for v in [3,4,5,6] if v!=goal)][:4])
    st.caption(f"현재가 대비 {(target/price-1)*100:+.1f}% · 최근 12개월 배당금이 유지된다고 가정한 세전 가격이에요.")
    amount=st.session_state.get("budget510",1000)
    st.markdown(f"**{amount:,}만원 투자 시 세전 연 {amount*y*100:,.0f}원** · 월평균 {amount*y*100/12:,.0f}원")
    if selected_ticker in set(SEED_CODES)|{"PEP","MCD","BRO","MKC"} or selected_ticker in universe510()[2]:
        if st.button("이 기업의 실적과 매력도 보기"):
            st.switch_page(COMPANY_PAGE,query_params={"ticker":selected_ticker,"via":"div"})
    tab1,tab2,tab3=st.tabs(["5개년 배당","실수령 계산기","출처"])
    with tab1:
        st.caption("최근 5개 완료 연도 기준 · 주당 배당금은 해당 연도 배당락일 기준 합계입니다.")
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
    fx=load_usdkrw()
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
                st.write(f"**세전 매수가 기준 배당률:** {fmt_pct(gross_yoc)}")
                st.write(f"**세후 매수가 기준 배당률:** {fmt_pct(net_yoc)}")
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

        st.caption("배당 및 주가는 Yahoo Finance의 배당락일과 종가 기준입니다. 현재 배당률은 최근 12개월 주당 배당금 ÷ 현재가입니다.")
        st.markdown("[배당성향 계산 기준 · Morningstar](https://www.morningstar.com/investing-terms/dividend-payout-ratio)")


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


# No font ligatures are needed for the menu. Some mobile browsers substitute
# the phone font even for Material Symbols and paint the icon names as text.
def icon_css520():
    icons={
        "market":'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
        "timing":'<path d="M3 20v-4 M9 20v-7 M15 20v-5 M21 20V9 M3 11l6-5 6 3 6-6 M16 3h5v5"/>',
        "dividends":'<rect x="5.5" y="4.5" width="16" height="12" rx="2"/><circle cx="13.5" cy="10.5" r="2.8"/><path d="M2.5 8v10a2 2 0 0 0 2 2H18"/>',
        "sectors":'<path d="M12 2 7 10h10Z"/><rect x="3" y="14" width="7" height="7" rx="1"/><circle cx="17.5" cy="17.5" r="3.7"/>',
        "insiders":'<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a7 7 0 0 1 11-5m5 0v8m-4-4h8"/>',
        "open":'<path d="m5 6 6 6-6 6m8-12 6 6-6 6"/>',
        "close":'<path d="m11 6-6 6 6 6m8-12-6 6 6 6"/>',
        "search":'<circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/>',
        "right":'<path d="m9 6 6 6-6 6"/>',
        "down":'<path d="m6 9 6 6 6-6"/>',
    }
    def mask(k):
        svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+icons[k]+'</svg>'
        return "url(data:image/svg+xml;base64,"+b64encode(svg.encode()).decode()+")"
    nav='[data-testid="stSidebarNavLink"]'
    material=' [data-testid="stIconMaterial"]'
    def glyph(which,size):
        return (f'box-sizing:border-box;display:inline-block!important;width:{size}px!important;'
                f'height:{size}px!important;flex:0 0 {size}px;overflow:hidden!important;'
                'font-size:0!important;line-height:0!important;letter-spacing:0!important;'
                f'background:currentColor!important;--glyph520:{mask(which)};'
                '-webkit-mask:var(--glyph520) center/contain no-repeat;mask:var(--glyph520) center/contain no-repeat;')
    css=nav+'::before{content:"";margin-inline-end:9px;opacity:.83;'+glyph("market",18)+'}'
    for route in ("timing","dividends","sectors","insiders"):
        css+=nav+f'[href$="/{route}"]::before,'+nav+f'[href$="/{route}/"]::before'+'{--glyph520:'+mask(route)+';}'
    for test,which,size in (("stSidebarCollapseButton","close",24),("stExpandSidebarButton","open",24),
                            ("stTextInputIcon","search",18)):
        css+=f'[data-testid="{test}"]'+material+'{'+glyph(which,size)+'}'
    exp='[data-testid="stExpander"] details'
    css+=exp+' > summary'+material+'{'+glyph("right",18)+'transform:none!important;}'
    css+=exp+'[open] > summary'+material+'{--glyph520:'+mask("down")+';}'
    return '<style>'+css+'</style>'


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
    <div class="head"><div><div class="kicker">US MARKETS　/　V5.24</div>
    <div class="title">미국 시장 한눈에</div></div>
    <div class="sub">최근 최대 60거래일 추이<span class="long-note"> · 상단은 전일 대비 · 하단은 해당 시점부터의 변동</span><span class="short-note"> · 등락은 전일 대비</span></div></div>
    {alert}<div class="grid indices">{index_cards}</div>
    <div class="grid indicators">{other_cards}</div>{policy_panel()}</div>""")
    st.caption("각 카드의 기준일에서 7일 전과 한 달 전을 비교합니다. 휴장일은 직전 거래일을 사용하며, 공포·탐욕 지수는 CNN이 제공하는 비교값을 사용합니다.")
    st.caption("시세에는 지연이 있을 수 있습니다. FOMC 이력은 고정 자료입니다.")
    if st.button("시장 지표 다시 조회"):
        overview_data.clear()
        load_fear_and_greed.clear()
        load_usdkrw.clear()
        st.rerun()


# V5.24 — 선택 기업의 주당순이익과 실적을 보여준다.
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
    chart516(data)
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
    valuation523(data,report)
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
    "BRO":"AON MRSH",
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
    "CAT":"DE 6301.T CMI", "TXN":"ADI NXPI MCHP", "CRWD":"PANW S FTNT",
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
    return json.loads(sec_bytes523(url,limit))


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
        parsed=filing57(eps_facts523(cik),cik)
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
NEW_EPS516={
    'FCX': (831259, '0000831259-26-000012', '2026-02-13', 2025, (1.28, 1.3, 1.52)),
    'AEP': (4904, '0000004904-26-000013', '2026-02-12', 2025, (4.24, 5.58, 6.66)),
    'AMT': (1053507, '0001053507-26-000035', '2026-02-24', 2025, (3.18, 4.82, 5.4)),
    'APD': (2969, '0000002969-26-000050', '2026-11-19', 2026, (17.18, -1.77, 2.39)),
    'CEG': (1868275, '0001868275-26-000032', '2026-02-24', 2025, (5.01, 11.89, 7.4)),
    'COP': (1163165, '0001163165-26-000009', '2026-02-17', 2025, (9.06, 7.81, 6.35)),
    'D': (715957, '0001193125-26-063120', '2026-02-23', 2025, (2.25, 2.33, 3.45)),
    'DE': (315189, '0001104659-26-138268', '2026-12-17', 2026, (25.62, 18.5, 17.95)),
    'DLR': (1297996, '0001104659-26-015365', '2026-02-13', 2025, (2.88, 1.61, 3.58)),
    'DUK': (1326160, '0001326160-26-000014', '2026-02-26', 2025, (3.54, 5.71, 6.31)),
    'ECL': (31462, '0001104659-26-018357', '2026-02-23', 2025, (4.79, 7.37, 7.28)),
    'EQIX': (1101239, '0001101239-26-000032', '2026-02-11', 2025, (10.31, 8.5, 13.76)),
    'GEV': (1996810, '0001996810-26-000015', '2026-01-29', 2025, (-1.6, 5.58, 17.69)),
    'LOW': (60667, '0000060667-26-000029', '2026-03-23', 2025, (13.2, 12.23, 11.85)),
    'MPC': (1510295, '0001510295-26-000009', '2026-02-26', 2025, (23.63, 10.08, 13.22)),
    'NEE': (753308, '0000753308-26-000015', '2026-02-13', 2025, (3.6, 3.37, 3.3)),
    'NEM': (1164727, '0001164727-26-000010', '2026-02-19', 2025, (-2.97, 2.92, 6.39)),
    'PLD': (1045609, '0001193125-26-051453', '2026-02-13', 2025, (3.29, 4.01, 3.56)),
    'PSX': (1534701, '0001534701-26-000006', '2026-02-20', 2025, (15.48, 4.99, 10.79)),
    'SHW': (89800, '0000089800-26-000008', '2026-02-19', 2025, (9.25, 10.55, 10.26)),
    'SO': (92122, '0000092122-26-000006', '2026-02-19', 2025, (3.62, 3.99, 3.92)),
    'SPG': (1063761, '0001104659-26-019419', '2026-02-25', 2025, (6.98, 7.26, 14.17)),
    'TJX': (109198, '0000109198-26-000008', '2026-03-31', 2026, (3.86, 4.26, 4.87)),
    'TMUS': (1283699, '0001283699-26-000010', '2026-02-11', 2025, (6.93, 9.66, 9.72)),
    'UNP': (100885, '0000100885-26-000037', '2026-02-06', 2025, (10.45, 11.09, 11.98)),
    'VLO': (1035002, '0001628280-26-011499', '2026-02-25', 2025, (24.92, 8.58, 7.57)),
    'VZ': (732712, '0000732712-26-000007', '2026-02-17', 2025, (2.75, 4.14, 4.06)),
    'WELL': (766704, '0000766704-26-000010', '2026-02-12', 2025, (0.66, 1.57, 1.39)),
}
NEW_FY516={
    'FCX': (2025, '2025-12-31'),
    'AEP': (2025, '2025-12-31'),
    'AMT': (2025, '2025-12-31'),
    'APD': (2026, '2026-09-30'),
    'CEG': (2025, '2025-12-31'),
    'COP': (2025, '2025-12-31'),
    'D': (2025, '2025-12-31'),
    'DE': (2026, '2026-11-01'),
    'DLR': (2025, '2025-12-31'),
    'DUK': (2025, '2025-12-31'),
    'ECL': (2025, '2025-12-31'),
    'EQIX': (2025, '2025-12-31'),
    'GEV': (2025, '2025-12-31'),
    'LOW': (2025, '2026-01-30'),
    'MPC': (2025, '2025-12-31'),
    'NEE': (2025, '2025-12-31'),
    'NEM': (2025, '2025-12-31'),
    'PLD': (2025, '2025-12-31'),
    'PSX': (2025, '2025-12-31'),
    'SHW': (2025, '2025-12-31'),
    'SO': (2025, '2025-12-31'),
    'SPG': (2025, '2025-12-31'),
    'TJX': (2026, '2026-01-31'),
    'TMUS': (2025, '2025-12-31'),
    'UNP': (2025, '2025-12-31'),
    'VLO': (2025, '2025-12-31'),
    'VZ': (2025, '2025-12-31'),
    'WELL': (2025, '2025-12-31'),
}
EPS57.update(NEW_EPS516)
FY27_ANCHORS.update(NEW_FY516)
KOREAN_NAMES.update({"MKC":"맥코믹","BRO":"브라운 앤 브라운"})
EPS57.update({"MKC":(63754,"0000063754-26-000037","2026-01-22",2025,(2.52,2.92,2.93)),
              "BRO":(79282,"0001193125-26-046984","2026-02-12",2025,(3.05,3.46,3.16))})
FY27_ANCHORS.update({"MKC":(2025,"2025-11-30"),"BRO":(2025,"2025-12-31")})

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



# V5.24. Saved values are a dated recovery copy, never interpreted as live data.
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
PRICE_DAY511='2026-12-18'
PRICES511={
    'AAPL': [337.76, 360.83],
    'ABBV': [285.17, 302.98],
    'AEP': [124.0, 140.58],
    'AMAT': [328.26, 739.67],
    'AMD': [512.84, 658.52],
    'AMGN': [475.54, 488.53],
    'AMT': [198.26, 202.5],
    'AMZN': [264.38, 287.2],
    'ANET': [226.2, 229.68],
    'APD': [289.32, 325.29],
    'AVGO': [391.05, 495.0],
    'BAC': [46.56, 65.23],
    'BRK-B': [576.17, 596.92],
    'CAT': [571.11, 1073.46],
    'CEG': [273.67, 378.5],
    'COP': [129.81, 154.28],
    'COST': [1041.02, 1123.67],
    'CRWD': [255.14, 286.99],
    'CSCO': [130.97, 132.32],
    'CVX': [200.57, 236.48],
    'D': [65.38, 72.99],
    'DE': [622.73, 721.22],
    'DELL': [354.25, 595.51],
    'DIS': [129.12, 134.39],
    'DLR': [172.85, 208.14],
    'DUK': [125.48, 134.49],
    'ECL': [302.02, 318.93],
    'EQIX': [1054.3101, 1128.6801],
    'FCX': [50.89, 80.24],
    'GE': [339.44, 388.84],
    'GEV': [817.66, 1195.9399],
    'GOOGL': [282.49, 408.61],
    'GS': [822.92, 1153.99],
    'HD': [332.2, 397.63],
    'IBM': [276.58, 332.46],
    'INTC': [58.8, 142.35],
    'JNJ': [254.11, 290.25],
    'JPM': [304.23, 366.5],
    'KO': [93.38, 100.56],
    'LIN': [494.15, 548.2],
    'LLY': [1315.0, 1475.25],
    'LOW': [218.2, 293.06],
    'LRCX': [197.18, 438.5],
    'LULU': [90.66, 217.22],
    'MA': [654.8, 682.16],
    'MCD': [282.6, 341.75],
    'META': [712.46, 779.82],
    'MPC': [359.81, 493.98],
    'MRK': [136.02, 156.92],
    'MS': [168.21, 232.25],
    'MSFT': [452.15, 559.15],
    'MU': [806.37, 1255.0],
    'NEE': [82.24, 98.75],
    'NEM': [106.12, 135.29],
    'NFLX': [61.53, 108.95],
    'NKE': [31.75, 68.49],
    'NVDA': [141.22, 243.37],
    'ORCL': [120.46, 250.25],
    'PANW': [487.45, 503.5],
    'PEP': [139.37, 171.48],
    'PG': [174.28, 178.24],
    'PLD': [128.86, 153.35],
    'PLTR': [204.26, 212.94],
    'PM': [180.94, 214.35],
    'PSX': [246.47, 299.39],
    'RTX': [201.7, 226.88],
    'SHW': [340.77, 377.77],
    'SO': [91.78, 99.58],
    'SPG': [221.65, 238.5],
    'TJX': [140.01, 170.0],
    'TMO': [712.39, 727.56],
    'TMUS': [164.96, 224.75],
    'TSLA': [393.33, 498.83],
    'TXN': [299.9, 334.03],
    'UNH': [347.28, 461.62],
    'UNP': [281.92, 315.99],
    'V': [428.21, 442.23],
    'VLO': [357.36, 461.52],
    'VZ': [50.11, 51.68],
    'WELL': [253.47, 258.29],
    'WFC': [78.4, 97.76],
    'WMT': [121.78, 135.16],
    'XOM': [154.31, 188.5],
}

LINE_DAY516=PRICE_DAY511
LINE_START516='2026-09-25'
HISTORY516={
    'AAPL': [341.07, 338.4, 329.4, 333.02, 330.32, 333.69, 332.89, 333.63, 336.67, 340.42, 336.64, 340.97, 341.27, 342.96, 342.0, 343.46, 342.94, 339.5, 343.99, 348.22, 347.73, 343.91, 347.1, 343.83, 348.91, 344.63, 338.32, 331.9, 349.51, 344.17, 342.37, 350.69, 348.51, 355.63, 354.88, 356.27, 352.78, 351.91, 352.45, 349.21, 342.56, 349.08, 354.07, 355.58, 358.54, 354.0, 351.19, 350.95, 346.85, 345.87, 349.46, 354.05, 352.27, 341.43, 338.65, 332.67, 327.68, 326.57, 328.73, 337.76],
    'ABBV': [264.34, 266.28, 263.29, 261.59, 259.93, 262.82, 265.76, 266.69, 271.36, 272.42, 276.47, 281.12, 274.36, 283.48, 283.4, 285.42, 282.68, 289.08, 284.8, 285.19, 285.64, 286.74, 286.39, 285.99, 290.79, 294.89, 288.84, 286.0, 294.83, 288.24, 291.31, 293.3, 293.89, 294.98, 294.45, 295.03, 294.55, 292.82, 286.01, 283.54, 286.2, 288.45, 300.28, 294.48, 291.88, 291.1, 284.83, 286.2, 285.6, 289.55, 289.37, 290.91, 291.54, 293.04, 290.78, 286.58, 280.53, 284.5, 284.88, 285.17],
    'AEP': [118.35, 118.2, 119.3, 118.64, 119.75, 119.57, 119.73, 121.67, 122.08, 122.32, 122.81, 124.23, 125.65, 126.13, 124.29, 127.14, 124.72, 127.22, 127.39, 130.64, 129.69, 129.22, 130.3, 128.2, 129.34, 130.21, 130.33, 129.86, 129.24, 126.77, 126.53, 128.33, 127.84, 129.21, 128.91, 129.18, 129.34, 125.97, 126.5, 124.97, 125.14, 127.19, 127.3, 127.59, 127.67, 127.02, 127.97, 130.29, 130.3, 129.68, 128.36, 126.19, 127.67, 124.07, 121.17, 122.81, 121.02, 121.53, 123.54, 124.0],
    'AMAT': [485.0, 486.76, 512.01, 511.38, 529.3, 540.04, 542.28, 530.27, 520.65, 509.57, 507.03, 497.53, 464.24, 446.63, 430.01, 409.29, 413.11, 404.98, 408.94, 375.58, 377.24, 387.59, 395.93, 416.0, 421.66, 390.09, 374.53, 381.92, 369.4, 319.25, 332.72, 370.55, 372.53, 395.08, 380.95, 370.5, 350.25, 349.23, 352.3, 338.93, 302.63, 346.87, 323.76, 311.18, 322.04, 331.63, 345.56, 331.23, 344.08, 321.6, 312.06, 316.38, 325.98, 296.9, 309.87, 297.27, 290.13, 304.9, 326.57, 328.26],
    'AMD': [630.63, 607.87, 607.57, 611.76, 615.73, 633.91, 631.75, 649.42, 645.86, 620.68, 608.1, 594.24, 605.53, 570.82, 562.23, 528.75, 538.05, 534.74, 552.72, 507.93, 516.79, 531.28, 560.26, 578.44, 566.42, 504.8, 466.84, 483.9, 488.78, 404.4, 449.04, 508.58, 515.21, 552.9, 585.3, 534.06, 504.28, 503.41, 530.14, 489.19, 424.39, 453.46, 413.27, 406.03, 424.54, 427.78, 463.7, 457.75, 490.43, 451.14, 428.69, 418.96, 437.85, 407.45, 420.28, 408.5, 415.79, 454.45, 507.18, 512.84],
    'AMGN': [414.61, 418.13, 423.64, 421.51, 407.27, 403.04, 402.98, 402.6, 413.08, 407.44, 414.87, 417.57, 412.84, 426.11, 434.03, 432.49, 424.94, 438.94, 438.34, 447.28, 439.26, 444.63, 447.95, 451.83, 460.73, 466.01, 465.45, 461.26, 478.48, 460.28, 460.42, 465.23, 465.23, 468.11, 467.06, 465.67, 462.32, 457.93, 443.89, 438.82, 435.64, 449.04, 473.94, 469.24, 474.08, 466.52, 466.63, 482.4, 477.52, 485.35, 481.26, 481.12, 481.92, 471.67, 472.32, 474.83, 464.08, 466.91, 471.95, 475.54],
    'AMT': [169.03, 168.0, 167.35, 163.69, 161.06, 162.2, 162.26, 164.78, 166.18, 166.73, 182.24, 182.56, 179.43, 179.4, 181.36, 185.27, 183.03, 183.56, 177.64, 181.57, 188.97, 188.28, 183.83, 183.75, 185.88, 187.78, 188.3, 187.29, 194.86, 193.99, 188.79, 189.0, 190.37, 190.24, 189.79, 191.64, 190.74, 183.18, 184.82, 181.15, 184.21, 179.31, 182.83, 184.59, 184.93, 184.57, 182.17, 182.89, 181.78, 187.78, 188.84, 186.76, 190.65, 188.02, 189.2, 189.51, 191.53, 195.61, 196.13, 198.26],
    'AMZN': [249.67, 246.15, 246.67, 249.15, 248.23, 251.52, 251.4, 256.29, 259.92, 254.06, 262.43, 259.53, 258.58, 254.08, 254.76, 250.0, 262.45, 262.63, 262.37, 250.38, 248.0, 249.09, 253.1, 254.6, 243.79, 240.35, 245.63, 250.69, 266.03, 260.21, 259.3, 266.93, 270.87, 266.17, 267.44, 266.66, 257.75, 257.89, 267.74, 257.37, 246.82, 255.39, 252.29, 244.43, 254.12, 258.74, 262.48, 262.47, 258.78, 254.52, 255.26, 259.43, 257.55, 249.89, 252.39, 253.28, 250.87, 250.29, 259.43, 264.38],
    'ANET': [206.55, 204.92, 202.86, 203.59, 204.49, 207.35, 206.9, 215.36, 215.83, 210.97, 216.74, 210.88, 204.52, 195.42, 185.58, 176.98, 182.95, 181.19, 184.33, 171.07, 172.37, 177.24, 187.0, 186.72, 184.22, 168.86, 164.14, 169.91, 178.48, 159.16, 170.8, 186.17, 185.02, 196.68, 206.63, 197.29, 187.02, 186.42, 193.94, 189.59, 167.62, 178.31, 168.56, 163.99, 174.73, 182.13, 195.71, 198.88, 201.15, 196.05, 191.2, 193.62, 195.0, 188.07, 189.56, 189.23, 190.48, 204.11, 219.67, 226.2],
    'APD': [281.76, 278.75, 279.19, 278.23, 273.33, 277.57, 279.45, 281.0, 278.12, 278.38, 281.26, 283.87, 288.96, 292.53, 296.6, 299.59, 298.65, 302.58, 302.66, 308.22, 307.15, 305.72, 307.11, 307.2, 311.75, 316.43, 316.03, 312.97, 318.87, 309.49, 304.84, 311.08, 312.25, 315.18, 316.2, 316.53, 313.9, 306.92, 308.11, 303.83, 297.09, 304.18, 308.58, 314.26, 319.09, 318.21, 314.77, 320.99, 323.63, 318.48, 314.03, 310.55, 309.02, 297.83, 294.32, 291.97, 283.37, 281.89, 288.83, 289.32],
    'AVGO': [352.81, 349.57, 355.1, 351.19, 343.64, 355.14, 362.51, 375.81, 376.51, 360.14, 361.54, 354.73, 357.31, 346.25, 344.33, 328.75, 334.59, 334.37, 337.8, 323.24, 321.68, 329.17, 342.33, 351.81, 345.0, 326.08, 322.23, 332.13, 325.48, 291.53, 293.69, 319.48, 331.98, 345.22, 364.36, 347.01, 333.4, 341.6, 354.05, 346.65, 304.41, 313.55, 301.08, 300.86, 312.34, 324.3, 341.86, 340.36, 344.08, 317.18, 310.22, 312.04, 316.37, 322.66, 350.8, 348.12, 349.95, 360.68, 389.05, 391.05],
    'BAC': [56.7, 55.47, 54.96, 54.43, 53.73, 53.75, 54.0, 54.09, 53.52, 53.61, 54.32, 54.58, 53.96, 51.39, 51.7, 51.23, 50.39, 50.64, 50.78, 51.08, 50.56, 50.52, 50.68, 50.85, 51.14, 50.01, 49.57, 49.66, 51.63, 49.76, 49.42, 50.55, 50.68, 50.67, 50.51, 51.02, 50.08, 49.44, 48.91, 48.57, 47.04, 48.14, 48.56, 48.54, 49.07, 48.64, 48.7, 48.5, 47.49, 46.8, 46.54, 46.54, 46.44, 45.32, 45.33, 44.26, 44.21, 44.78, 46.11, 46.56],
    'BRK-B': [505.48, 503.09, 502.35, 497.95, 500.5, 502.65, 504.26, 505.54, 506.25, 511.05, 515.62, 517.6, 520.59, 526.35, 525.68, 532.02, 532.23, 539.82, 538.99, 546.97, 542.19, 548.56, 542.99, 540.34, 541.96, 542.49, 556.11, 557.07, 579.09, 572.33, 570.89, 575.25, 583.34, 588.24, 589.83, 592.94, 592.85, 586.76, 574.62, 572.04, 570.0, 572.36, 577.21, 579.32, 580.79, 574.12, 573.72, 575.96, 574.46, 581.95, 576.28, 577.37, 571.49, 563.55, 560.72, 561.38, 554.25, 558.17, 566.62, 576.17],
    'CAT': [821.58, 819.95, 826.64, 810.79, 826.35, 845.42, 848.14, 863.44, 813.83, 796.18, 800.47, 799.37, 772.78, 748.98, 735.64, 730.76, 725.79, 725.24, 740.21, 704.05, 687.0, 692.13, 713.31, 713.38, 647.39, 622.75, 613.62, 623.94, 591.3, 553.64, 558.63, 598.88, 584.57, 601.61, 605.28, 600.2, 570.49, 570.79, 558.77, 537.37, 510.45, 547.04, 540.63, 543.69, 561.74, 572.28, 590.01, 586.16, 596.11, 586.44, 563.69, 563.4, 574.87, 530.2, 530.0, 532.2, 528.5, 544.63, 569.64, 571.11],
    'CEG': [263.27, 260.43, 264.58, 254.02, 258.92, 257.49, 267.62, 300.4, 299.59, 285.07, 298.07, 293.89, 295.79, 279.54, 275.0, 271.37, 263.19, 258.84, 270.74, 255.21, 253.45, 252.48, 258.98, 258.08, 264.58, 262.38, 257.25, 263.4, 245.72, 239.65, 249.95, 276.09, 267.76, 274.73, 282.4, 280.2, 277.82, 268.07, 262.74, 252.03, 237.41, 251.72, 244.84, 235.28, 238.1, 239.7, 253.43, 261.14, 263.5, 248.05, 243.23, 240.12, 242.32, 233.16, 225.93, 235.7, 242.28, 252.0, 268.03, 273.67],
    'COP': [127.3, 126.04, 125.44, 125.15, 127.06, 126.75, 128.4, 129.35, 129.84, 134.19, 134.1, 137.56, 140.9, 142.34, 141.73, 146.51, 145.24, 145.95, 145.67, 145.63, 150.8, 151.37, 147.96, 149.06, 150.03, 154.03, 146.84, 144.4, 136.94, 135.46, 136.27, 134.47, 135.59, 137.86, 140.06, 142.28, 140.52, 139.48, 134.4, 134.99, 136.12, 132.19, 134.64, 135.02, 136.8, 138.48, 140.0, 140.68, 137.51, 137.33, 136.01, 136.75, 136.12, 135.2, 128.37, 125.27, 123.04, 123.54, 127.07, 129.81],
    'COST': [922.77, 922.92, 924.59, 910.34, 914.94, 920.65, 923.52, 935.68, 942.25, 947.92, 946.92, 959.44, 954.63, 982.0, 978.01, 989.11, 995.53, 994.61, 998.31, 1018.21, 1003.32, 1005.16, 992.13, 982.73, 996.08, 1012.28, 1040.55, 1019.26, 1046.47, 1065.59, 1053.56, 1066.18, 1066.14, 1087.61, 1092.21, 1106.21, 1113.74, 1110.08, 1096.62, 1093.83, 1102.15, 1097.91, 1091.71, 1086.81, 1097.81, 1079.73, 1077.06, 1090.29, 1095.26, 1105.04, 1096.73, 1085.86, 1081.25, 1066.32, 1048.88, 1036.56, 1011.81, 1013.51, 1019.7, 1041.02],
    'CRWD': [252.13, 259.25, 262.74, 264.75, 266.09, 270.04, 272.67, 278.86, 265.44, 263.01, 275.04, 263.01, 261.21, 249.29, 244.57, 227.39, 228.1, 227.37, 239.34, 237.94, 257.57, 261.83, 268.02, 266.66, 261.15, 250.43, 241.81, 244.68, 241.0, 217.2, 216.9, 228.58, 225.76, 229.06, 229.87, 226.61, 223.21, 219.58, 237.03, 243.46, 229.44, 208.97, 210.86, 209.3, 217.2, 235.24, 232.97, 239.25, 271.62, 267.31, 245.47, 257.23, 246.37, 234.57, 231.4, 227.34, 231.75, 235.13, 241.1, 255.14],
    'CSCO': [106.7, 106.74, 106.94, 107.63, 108.76, 112.2, 112.82, 117.94, 117.39, 114.89, 118.39, 115.34, 115.07, 113.64, 109.85, 107.39, 106.5, 106.71, 107.26, 104.89, 106.5, 110.24, 111.38, 110.29, 108.59, 104.51, 101.61, 102.97, 103.61, 95.72, 93.85, 98.65, 98.15, 100.76, 102.01, 95.64, 94.52, 95.11, 97.18, 94.7, 90.64, 96.8, 93.99, 94.2, 97.04, 98.13, 101.68, 101.44, 109.06, 109.46, 110.64, 117.01, 120.57, 116.08, 117.58, 119.01, 118.44, 120.15, 125.22, 130.97],
    'CVX': [204.45, 206.37, 204.38, 204.21, 207.1, 206.69, 206.47, 207.58, 205.15, 211.55, 211.98, 215.0, 217.73, 222.04, 219.32, 224.99, 224.37, 225.71, 226.78, 226.68, 233.21, 232.01, 228.23, 229.2, 231.46, 235.52, 227.77, 225.27, 216.96, 212.93, 212.61, 210.78, 211.22, 213.28, 216.35, 219.89, 217.14, 216.13, 205.88, 206.5, 208.37, 206.17, 208.73, 210.95, 212.45, 211.99, 213.61, 215.67, 212.33, 212.31, 212.02, 212.45, 212.37, 210.08, 198.47, 196.88, 191.42, 192.81, 196.74, 200.57],
    'D': [60.68, 60.28, 60.64, 60.52, 60.76, 61.31, 61.02, 62.0, 61.53, 61.75, 61.64, 62.45, 62.3, 62.8, 62.86, 63.56, 62.21, 62.84, 62.33, 65.4, 65.2, 65.1, 65.36, 64.28, 65.12, 66.62, 67.72, 66.78, 69.75, 69.64, 68.6, 68.24, 68.37, 68.06, 67.51, 67.66, 67.8, 67.28, 67.39, 66.65, 66.28, 66.79, 67.29, 67.99, 67.94, 68.14, 68.67, 69.94, 69.83, 69.17, 68.82, 67.79, 67.25, 65.67, 63.72, 63.65, 62.84, 63.41, 64.58, 65.38],
    'DE': [690.46, 689.59, 680.5, 671.55, 667.26, 687.0, 682.2, 682.79, 656.87, 652.58, 620.93, 632.61, 650.0, 650.38, 650.67, 641.86, 627.0, 632.2, 636.54, 643.62, 646.15, 641.25, 639.58, 640.67, 660.0, 675.48, 667.6, 665.83, 676.5, 663.31, 671.65, 691.28, 687.64, 691.75, 678.79, 673.54, 653.99, 649.23, 644.75, 624.89, 609.25, 633.03, 613.76, 641.02, 654.24, 658.96, 653.14, 645.51, 665.79, 670.16, 661.22, 652.69, 663.88, 634.52, 629.22, 626.12, 612.11, 604.01, 613.52, 622.73],
    'DELL': [562.89, 543.43, 539.59, 537.95, 541.74, 562.52, 552.29, 574.0, 578.96, 574.55, 586.06, 576.76, 572.47, 507.93, 473.39, 451.71, 455.44, 461.56, 485.88, 452.95, 456.44, 467.09, 501.96, 493.79, 475.51, 424.3, 392.78, 408.4, 372.36, 316.91, 328.53, 346.31, 334.38, 373.68, 371.17, 344.53, 320.55, 322.79, 313.11, 312.54, 278.02, 334.91, 295.28, 297.06, 316.96, 328.4, 353.01, 357.15, 376.18, 355.17, 334.14, 341.99, 354.01, 329.99, 300.8, 298.61, 298.3, 322.7, 349.76, 354.25],
    'DIS': [106.15, 105.59, 105.41, 104.9, 101.33, 102.19, 103.61, 104.03, 104.75, 107.02, 108.05, 108.49, 108.58, 108.99, 110.68, 110.59, 109.59, 111.67, 111.83, 113.13, 112.52, 110.4, 110.23, 109.04, 110.91, 110.94, 113.11, 114.18, 118.95, 117.22, 116.75, 119.12, 119.21, 119.65, 118.23, 118.97, 118.7, 116.94, 122.36, 120.25, 117.98, 120.27, 122.51, 125.6, 127.24, 128.59, 130.98, 131.35, 129.95, 130.03, 132.94, 133.07, 133.17, 132.41, 131.7, 132.21, 129.72, 126.24, 126.37, 129.12],
    'DLR': [178.61, 177.18, 176.56, 175.53, 176.49, 178.55, 179.87, 184.65, 180.47, 176.07, 178.76, 180.16, 178.14, 172.09, 174.47, 175.97, 173.0, 175.31, 176.31, 170.94, 172.37, 174.53, 179.01, 179.77, 182.91, 180.7, 175.95, 180.25, 184.88, 174.67, 174.2, 180.1, 180.88, 181.13, 183.47, 179.99, 178.77, 176.53, 178.31, 174.02, 162.46, 167.41, 165.32, 166.43, 167.16, 164.08, 169.93, 171.26, 171.25, 169.42, 166.4, 166.61, 170.56, 161.8, 162.65, 160.88, 164.79, 167.77, 172.14, 172.85],
    'DUK': [113.35, 113.41, 114.21, 114.01, 113.74, 114.13, 113.84, 115.66, 115.5, 116.84, 116.65, 117.69, 118.19, 119.64, 118.88, 121.47, 119.27, 121.33, 120.67, 125.4, 124.98, 124.44, 124.8, 123.57, 125.9, 127.39, 128.38, 126.51, 129.59, 130.08, 127.78, 128.1, 128.94, 128.77, 128.59, 129.16, 130.59, 129.84, 130.05, 128.86, 129.78, 129.47, 130.96, 131.9, 131.91, 130.88, 130.44, 131.31, 131.35, 132.17, 132.09, 130.67, 129.78, 129.09, 126.85, 126.66, 125.39, 123.92, 125.28, 125.48],
    'ECL': [279.49, 280.23, 277.87, 274.58, 271.26, 273.7, 277.07, 280.82, 278.1, 281.69, 281.83, 284.3, 285.66, 287.71, 290.81, 288.89, 285.94, 288.16, 288.09, 292.3, 288.53, 288.89, 291.27, 292.41, 300.86, 302.98, 308.38, 304.68, 315.01, 305.83, 300.68, 306.74, 306.03, 307.86, 304.41, 309.27, 308.41, 302.59, 300.68, 297.32, 294.7, 305.91, 307.14, 308.89, 311.67, 309.72, 307.72, 310.43, 312.3, 313.33, 309.36, 309.57, 309.81, 300.0, 303.04, 301.91, 294.13, 296.92, 298.8, 302.02],
    'EQIX': [1008.08, 1011.07, 1015.27, 1011.58, 1012.33, 1025.72, 1023.44, 1047.36, 1031.77, 1011.16, 1026.06, 1032.6, 1019.4, 995.9, 996.26, 985.98, 975.71, 987.44, 995.0, 952.62, 955.03, 967.65, 999.38, 1007.66, 1036.67, 1013.7, 993.69, 1014.4, 1054.09, 997.35, 1012.71, 1054.5, 1050.0, 1068.06, 1072.77, 1053.79, 1043.06, 1034.83, 1036.5, 1018.05, 968.22, 999.4, 982.77, 978.22, 984.87, 983.3, 1009.92, 1010.13, 1016.84, 1014.52, 1007.85, 993.56, 1015.58, 978.38, 985.81, 978.43, 1020.18, 1034.4, 1049.55, 1054.31],
    'FCX': [72.31, 71.96, 70.79, 70.0, 69.28, 72.04, 72.6, 72.56, 71.86, 71.14, 73.69, 73.29, 72.42, 69.62, 70.06, 69.54, 69.75, 68.87, 68.9, 64.59, 65.18, 65.16, 65.95, 66.6, 66.14, 62.47, 62.97, 61.77, 62.6, 57.9, 59.42, 62.33, 60.31, 62.12, 60.45, 59.24, 55.19, 55.3, 51.45, 49.12, 45.99, 49.71, 47.73, 48.55, 50.77, 50.71, 52.42, 53.09, 53.82, 54.06, 52.54, 52.81, 53.89, 51.36, 51.04, 48.78, 47.79, 48.11, 50.49, 50.89],
    'GE': [327.09, 318.24, 317.89, 312.29, 312.39, 309.56, 306.34, 309.39, 303.62, 305.62, 308.2, 308.64, 307.63, 307.02, 312.0, 313.83, 311.28, 299.87, 295.88, 293.54, 285.64, 288.43, 297.66, 301.13, 313.05, 301.8, 315.78, 320.67, 329.45, 314.73, 323.24, 335.54, 337.91, 342.75, 330.86, 331.81, 325.18, 326.4, 328.1, 318.88, 309.62, 321.26, 318.03, 316.98, 323.94, 331.7, 337.01, 338.16, 339.54, 336.82, 332.61, 334.71, 346.12, 335.0, 346.19, 338.4, 329.15, 320.2, 331.85, 339.44],
    'GEV': [957.63, 949.77, 962.49, 950.49, 987.45, 988.7, 990.0, 1029.21, 997.09, 999.35, 1004.73, 996.8, 1004.04, 941.78, 926.44, 921.2, 908.44, 890.33, 925.92, 827.42, 815.0, 855.12, 895.08, 878.03, 887.85, 857.87, 862.25, 918.2, 832.83, 770.51, 774.11, 829.34, 797.04, 808.24, 818.49, 803.13, 763.57, 779.91, 772.22, 756.28, 699.33, 756.71, 720.65, 715.0, 735.31, 776.26, 802.72, 819.28, 841.39, 785.17, 731.42, 739.55, 741.49, 691.76, 684.93, 703.58, 706.16, 767.07, 805.2, 817.66],
    'GOOGL': [343.92, 342.75, 340.92, 344.08, 338.24, 343.5, 346.47, 347.68, 350.5, 348.29, 351.66, 352.72, 353.78, 347.64, 349.22, 340.59, 344.18, 340.28, 334.76, 324.22, 320.21, 316.8, 320.58, 324.89, 283.82, 279.84, 278.99, 280.03, 288.93, 282.57, 284.78, 288.15, 287.38, 293.45, 298.7, 295.77, 283.72, 280.2, 282.44, 272.66, 265.29, 282.1, 279.05, 273.1, 274.96, 295.16, 299.98, 291.63, 291.71, 285.39, 287.75, 284.55, 282.54, 271.98, 268.85, 266.59, 262.57, 266.0, 279.92, 282.49],
    'GS': [935.45, 916.28, 916.24, 900.36, 896.67, 902.56, 893.46, 897.18, 887.21, 882.59, 895.32, 893.95, 891.91, 878.72, 891.28, 881.26, 875.78, 884.81, 904.72, 891.3, 875.68, 893.28, 911.77, 925.17, 927.73, 894.55, 898.72, 896.09, 928.0, 868.95, 865.82, 906.22, 910.19, 926.81, 913.6, 916.56, 891.54, 877.52, 873.18, 847.53, 790.69, 823.62, 806.02, 801.03, 812.87, 830.53, 849.02, 846.95, 842.57, 819.5, 801.5, 806.23, 816.21, 790.64, 792.53, 778.32, 773.76, 792.94, 814.51, 822.92],
    'HD': [293.2, 289.89, 288.04, 284.49, 282.46, 282.85, 281.15, 286.69, 285.77, 295.47, 290.74, 290.62, 293.92, 295.51, 308.24, 309.63, 309.88, 315.11, 314.14, 327.73, 319.83, 319.38, 318.5, 317.56, 328.98, 329.2, 341.15, 333.66, 355.44, 349.94, 343.47, 353.42, 351.0, 351.31, 348.26, 348.69, 347.51, 339.01, 337.64, 336.68, 339.04, 346.06, 353.69, 361.26, 362.15, 355.29, 355.28, 356.33, 354.87, 356.79, 352.2, 348.43, 350.62, 345.15, 346.02, 339.63, 330.34, 328.54, 330.11, 332.2],
    'IBM': [225.51, 220.67, 219.99, 219.93, 225.62, 222.64, 221.58, 221.29, 220.51, 226.61, 227.13, 227.02, 230.78, 227.88, 234.12, 232.14, 236.39, 241.92, 251.46, 252.11, 253.56, 253.44, 250.25, 253.22, 258.28, 257.81, 252.51, 250.04, 254.32, 247.11, 245.0, 246.11, 244.53, 248.22, 244.67, 247.13, 242.51, 231.09, 228.53, 223.88, 224.44, 233.0, 235.62, 243.47, 248.08, 245.24, 246.54, 252.66, 274.67, 270.61, 268.08, 286.19, 283.59, 278.38, 275.3, 270.75, 265.64, 267.77, 270.82, 276.58],
    'INTC': [123.0, 116.03, 115.93, 120.23, 120.0, 119.33, 116.19, 112.5, 113.12, 107.08, 104.7, 101.35, 102.81, 98.12, 95.37, 89.85, 92.03, 91.69, 92.96, 85.49, 86.96, 90.47, 93.74, 95.53, 92.07, 65.76, 59.97, 60.55, 58.27, 52.25, 56.28, 59.37, 58.13, 62.5, 61.2, 59.66, 55.47, 55.17, 54.67, 55.72, 51.28, 59.66, 54.8, 54.47, 57.4, 59.2, 62.54, 60.5, 63.06, 58.51, 55.64, 55.35, 57.55, 53.28, 54.65, 51.86, 51.32, 53.65, 58.59, 58.8],
    'JNJ': [271.22, 271.95, 267.57, 264.74, 258.66, 256.03, 252.93, 254.78, 258.45, 256.48, 261.44, 263.73, 248.61, 253.91, 253.28, 255.56, 253.79, 259.36, 257.78, 267.61, 263.81, 266.3, 268.73, 271.04, 275.2, 273.2, 270.56, 266.17, 276.32, 272.32, 276.22, 282.11, 280.78, 280.41, 283.52, 285.75, 282.55, 278.7, 272.7, 267.14, 270.47, 270.05, 276.46, 273.94, 275.51, 270.96, 265.81, 267.53, 264.38, 268.29, 267.91, 267.84, 266.58, 257.19, 258.48, 259.54, 255.67, 253.5, 252.92, 254.11],
    'JPM': [343.06, 336.59, 334.98, 330.83, 333.18, 332.38, 332.38, 331.28, 329.58, 331.42, 332.99, 334.3, 331.43, 335.28, 335.53, 339.72, 333.53, 335.26, 335.19, 336.54, 331.58, 334.04, 335.79, 339.3, 343.58, 337.04, 340.58, 337.98, 352.11, 337.34, 334.49, 342.08, 342.07, 343.39, 342.82, 346.19, 338.21, 329.96, 324.11, 320.22, 310.53, 316.66, 317.1, 316.74, 322.96, 322.31, 324.11, 325.1, 320.91, 317.85, 314.78, 311.53, 312.69, 303.18, 302.9, 294.09, 290.41, 292.01, 300.9, 304.23],
    'KO': [87.81, 87.18, 86.84, 86.08, 86.1, 85.65, 86.51, 86.17, 85.82, 87.77, 88.05, 89.79, 90.11, 91.78, 92.0, 93.9, 93.42, 93.49, 92.68, 95.34, 92.71, 92.7, 91.18, 91.73, 92.82, 94.08, 95.83, 94.8, 95.8, 95.73, 95.67, 96.03, 96.91, 97.57, 97.44, 99.25, 99.48, 98.79, 98.09, 96.09, 96.99, 95.88, 97.62, 97.59, 97.4, 95.94, 93.98, 94.58, 94.85, 95.72, 96.34, 97.05, 96.08, 95.18, 94.18, 93.43, 93.33, 93.14, 92.79, 93.38],
    'LIN': [469.89, 472.04, 473.37, 474.65, 469.45, 479.48, 482.38, 489.95, 483.98, 481.7, 483.73, 487.35, 492.11, 492.7, 493.22, 498.43, 503.44, 501.89, 500.57, 510.36, 508.83, 507.56, 508.65, 508.16, 503.15, 514.24, 519.72, 511.55, 524.74, 521.23, 515.25, 520.33, 521.78, 526.55, 522.49, 526.06, 523.46, 515.11, 512.16, 510.21, 502.83, 517.0, 516.83, 524.61, 532.61, 530.34, 523.75, 523.16, 528.14, 528.92, 522.16, 517.4, 519.96, 507.98, 504.56, 500.69, 487.88, 487.91, 492.24, 494.15],
    'LLY': [1183.46, 1184.78, 1184.63, 1157.08, 1149.85, 1142.85, 1143.12, 1157.49, 1188.72, 1169.6, 1179.27, 1182.62, 1166.51, 1208.74, 1251.61, 1257.03, 1240.34, 1283.66, 1270.75, 1306.69, 1273.46, 1279.14, 1281.91, 1288.3, 1373.7, 1417.54, 1410.99, 1409.38, 1417.99, 1364.73, 1354.0, 1411.95, 1432.29, 1437.29, 1427.28, 1443.5, 1431.67, 1415.55, 1382.75, 1351.12, 1347.11, 1364.6, 1407.59, 1392.22, 1392.38, 1394.32, 1376.94, 1410.55, 1390.95, 1424.07, 1428.54, 1424.1, 1407.69, 1369.98, 1374.86, 1363.35, 1347.48, 1331.11, 1325.0, 1315.0],
    'LOW': [189.28, 187.66, 187.26, 184.29, 182.38, 180.8, 179.5, 183.67, 181.54, 188.85, 186.0, 185.57, 188.74, 188.31, 195.72, 197.38, 195.92, 198.53, 196.56, 204.37, 198.68, 198.22, 198.18, 198.4, 207.28, 209.07, 218.15, 213.38, 229.38, 227.24, 224.55, 232.1, 231.87, 231.6, 227.46, 227.73, 224.93, 220.46, 222.78, 219.14, 220.84, 226.14, 231.04, 235.65, 236.46, 236.67, 236.7, 236.47, 238.08, 239.53, 233.35, 230.36, 235.15, 228.39, 228.63, 225.07, 216.74, 215.51, 215.64, 218.2],
    'LRCX': [315.21, 314.47, 323.86, 328.51, 340.1, 347.49, 345.8, 333.89, 329.51, 320.59, 318.84, 309.56, 301.11, 286.92, 277.46, 263.94, 272.2, 263.45, 260.81, 230.15, 230.1, 237.5, 240.85, 253.82, 254.39, 239.11, 227.56, 230.72, 221.43, 185.2, 200.44, 221.31, 222.39, 235.88, 233.78, 225.92, 210.83, 210.69, 211.67, 203.68, 183.27, 209.76, 196.16, 185.01, 192.69, 198.08, 207.14, 199.11, 210.94, 196.5, 190.42, 188.97, 191.72, 177.87, 182.15, 174.49, 171.27, 184.87, 199.65, 197.18],
    'LULU': [101.3, 100.58, 96.87, 96.19, 95.86, 94.46, 93.14, 93.61, 91.88, 92.68, 94.5, 94.66, 94.34, 94.09, 99.09, 97.1, 97.76, 99.94, 96.53, 104.06, 99.01, 102.91, 104.59, 105.22, 109.82, 107.24, 107.83, 106.95, 112.06, 111.77, 110.79, 112.53, 110.37, 107.45, 104.46, 105.65, 105.46, 104.14, 110.78, 105.53, 102.62, 104.63, 106.05, 107.44, 108.01, 101.06, 103.89, 103.91, 103.14, 102.56, 96.89, 96.12, 99.64, 94.18, 95.68, 93.58, 90.46, 90.5, 92.37, 90.66],
    'MA': [567.65, 568.26, 563.58, 551.47, 550.0, 552.26, 564.59, 566.58, 570.06, 574.76, 589.14, 595.09, 604.8, 603.24, 616.32, 617.42, 616.4, 620.42, 622.62, 633.21, 623.6, 613.5, 609.85, 610.31, 635.7, 638.01, 658.1, 647.18, 672.68, 655.92, 652.7, 655.81, 658.84, 660.73, 652.6, 661.19, 661.71, 645.73, 643.37, 626.5, 625.59, 635.48, 647.44, 659.97, 666.96, 663.77, 661.42, 672.19, 666.83, 668.06, 674.55, 677.43, 676.7, 663.34, 661.33, 656.65, 639.88, 642.64, 645.77, 654.8],
    'MCD': [236.5, 233.6, 233.98, 230.94, 231.83, 231.89, 233.04, 232.45, 230.88, 236.9, 235.23, 235.65, 235.81, 238.31, 242.5, 242.97, 242.67, 246.52, 246.25, 252.63, 248.46, 250.83, 249.47, 250.5, 257.38, 258.12, 265.64, 263.04, 280.22, 278.04, 276.52, 281.44, 282.17, 274.8, 273.63, 271.97, 274.67, 275.82, 274.03, 272.35, 273.24, 276.38, 280.7, 283.5, 282.62, 278.42, 271.82, 278.6, 281.0, 284.64, 284.07, 283.35, 282.3, 283.32, 283.78, 287.52, 282.71, 279.0, 279.68, 282.6],
    'META': [751.66, 715.62, 738.79, 725.18, 725.93, 728.08, 741.9, 738.88, 721.31, 720.89, 718.67, 742.96, 762.5, 737.54, 736.72, 709.33, 705.44, 694.25, 697.52, 648.85, 642.62, 630.56, 620.19, 612.49, 624.52, 614.99, 606.73, 621.03, 630.0, 605.08, 610.15, 641.37, 641.39, 628.77, 623.61, 641.69, 626.41, 618.87, 616.38, 596.22, 560.84, 597.6, 589.82, 609.89, 628.96, 633.47, 647.97, 646.3, 627.51, 625.7, 650.6, 660.62, 651.17, 649.34, 687.34, 659.14, 657.72, 677.91, 703.8, 712.46],
    'MPC': [393.52, 389.44, 392.03, 395.42, 420.15, 422.33, 433.47, 432.36, 442.26, 463.34, 455.03, 458.81, 476.98, 484.92, 476.92, 478.07, 473.69, 475.04, 467.98, 459.28, 457.22, 470.64, 435.98, 440.77, 432.51, 444.73, 430.39, 427.34, 392.68, 377.32, 372.74, 389.88, 389.55, 402.84, 412.85, 414.65, 402.19, 395.61, 373.86, 367.93, 367.19, 357.69, 355.16, 346.27, 359.8, 371.64, 379.86, 378.74, 375.78, 376.21, 370.3, 362.08, 365.9, 358.23, 347.71, 344.2, 335.3, 340.47, 353.0, 359.81],
    'MRK': [148.78, 148.69, 149.28, 145.31, 143.81, 144.3, 139.54, 141.94, 142.79, 142.38, 145.6, 145.45, 141.98, 147.37, 145.19, 145.95, 143.63, 148.3, 149.88, 147.24, 145.27, 140.61, 141.82, 140.93, 146.33, 149.52, 148.36, 144.67, 150.36, 146.94, 146.73, 148.76, 148.05, 147.18, 146.95, 147.76, 144.46, 143.37, 137.78, 132.81, 133.72, 135.47, 141.57, 140.29, 141.32, 142.16, 141.1, 142.72, 142.75, 144.56, 143.05, 143.85, 141.91, 139.48, 139.17, 138.99, 135.94, 134.27, 137.89, 136.02],
    'MS': [196.31, 193.64, 192.76, 188.08, 188.01, 190.31, 190.19, 191.02, 189.71, 187.44, 190.02, 190.02, 186.64, 181.51, 182.1, 180.57, 178.47, 180.4, 187.01, 183.97, 179.49, 183.49, 186.91, 190.13, 190.0, 184.3, 185.73, 186.09, 193.97, 182.44, 181.44, 187.1, 187.56, 190.61, 189.17, 190.65, 185.57, 183.53, 181.17, 174.98, 165.67, 172.6, 168.79, 167.55, 170.88, 172.13, 174.82, 174.79, 173.73, 169.9, 167.29, 168.5, 168.44, 162.37, 162.16, 160.43, 158.24, 161.36, 167.8, 168.21],
    'MSFT': [516.17, 509.22, 508.96, 512.9, 512.8, 517.53, 525.18, 529.3, 529.76, 522.61, 535.07, 541.15, 543.45, 533.69, 539.44, 529.05, 533.52, 531.87, 532.95, 521.08, 524.51, 532.6, 531.33, 531.01, 530.14, 521.91, 507.12, 520.99, 555.8, 535.93, 530.61, 545.18, 533.16, 521.13, 523.0, 523.88, 517.99, 506.24, 508.29, 498.3, 484.52, 492.5, 496.13, 489.93, 492.85, 487.2, 475.46, 476.54, 467.11, 450.0, 458.57, 476.88, 457.89, 441.6, 439.91, 428.19, 422.28, 422.29, 439.2, 452.15],
    'MU': [1082.28, 1053.98, 1065.08, 1065.11, 1097.39, 1074.89, 1063.96, 1045.56, 1088.0, 1035.84, 1029.0, 989.04, 953.19, 914.13, 931.24, 878.84, 904.9, 896.07, 913.67, 856.49, 877.55, 903.7, 928.76, 983.23, 934.27, 884.74, 833.59, 855.1, 795.23, 656.39, 690.0, 733.15, 725.11, 811.3, 798.44, 778.31, 719.02, 712.42, 705.27, 690.44, 594.51, 707.7, 629.79, 601.25, 646.95, 690.46, 731.58, 719.51, 761.1, 727.08, 678.12, 665.15, 739.08, 709.77, 756.75, 739.65, 743.26, 801.79, 859.81, 806.37],
    'NEE': [76.08, 75.49, 75.89, 75.74, 76.35, 76.83, 76.28, 77.88, 77.06, 77.37, 77.38, 78.51, 78.22, 78.37, 78.96, 79.8, 78.17, 78.86, 78.28, 81.9, 82.1, 82.04, 82.42, 81.02, 82.14, 83.71, 85.03, 84.33, 88.45, 88.25, 86.95, 86.86, 86.27, 85.99, 85.29, 85.12, 85.34, 84.42, 84.78, 83.79, 83.45, 83.97, 84.58, 85.41, 84.95, 85.0, 85.73, 87.47, 87.44, 87.44, 87.03, 85.39, 84.91, 82.43, 80.04, 80.28, 79.2, 80.09, 81.33, 82.24],
    'NEM': [121.43, 116.05, 117.09, 115.34, 114.67, 115.56, 115.82, 116.39, 113.54, 115.55, 117.84, 117.15, 115.59, 111.56, 115.79, 118.6, 118.01, 116.81, 117.18, 114.11, 108.87, 110.39, 112.64, 113.92, 111.8, 106.61, 109.09, 107.47, 118.11, 119.71, 120.91, 125.16, 119.96, 118.47, 112.64, 113.14, 110.31, 111.26, 104.53, 100.05, 94.68, 100.73, 99.69, 101.44, 106.87, 105.56, 106.07, 108.26, 110.84, 114.43, 112.52, 111.36, 114.58, 107.53, 108.16, 103.45, 103.05, 102.86, 104.71, 106.12],
    'NFLX': [71.15, 69.23, 70.3, 69.58, 67.85, 67.06, 67.5, 68.69, 69.7, 71.57, 70.3, 70.61, 70.46, 70.57, 72.61, 70.53, 69.85, 68.69, 65.04, 67.05, 65.85, 63.9, 62.52, 61.99, 62.05, 62.08, 62.34, 63.42, 66.39, 65.56, 63.41, 63.95, 63.26, 64.54, 62.69, 62.15, 60.75, 59.68, 59.82, 58.46, 56.73, 58.1, 58.87, 59.41, 60.93, 61.58, 61.02, 60.2, 59.78, 57.98, 58.98, 59.46, 59.94, 59.99, 61.89, 59.41, 58.57, 59.6, 60.48, 61.53],
    'NKE': [35.75, 36.39, 35.84, 35.4, 35.15, 33.87, 33.96, 34.61, 34.36, 34.74, 34.71, 35.35, 35.33, 35.3, 37.14, 37.13, 37.21, 37.88, 37.53, 38.32, 37.3, 37.91, 37.56, 37.15, 38.42, 38.67, 39.12, 38.48, 40.49, 39.56, 38.59, 39.88, 38.67, 38.32, 37.76, 37.99, 38.26, 35.85, 36.31, 34.33, 32.92, 33.76, 35.75, 36.66, 37.32, 36.27, 35.36, 35.46, 36.07, 34.74, 34.19, 34.38, 35.25, 34.09, 34.16, 34.52, 33.8, 33.59, 34.01, 31.75],
    'NVDA': [225.07, 228.86, 227.21, 228.38, 230.86, 233.95, 238.9, 239.24, 237.47, 230.48, 229.28, 226.32, 228.52, 221.3, 217.23, 214.13, 217.09, 216.47, 221.97, 212.21, 210.96, 216.0, 217.94, 215.38, 213.66, 204.64, 202.06, 206.69, 200.13, 181.6, 186.64, 178.67, 168.89, 173.73, 166.19, 162.85, 156.14, 155.46, 150.96, 145.98, 125.53, 165.05, 155.38, 149.3, 150.49, 152.55, 156.67, 151.72, 150.57, 138.81, 130.87, 129.86, 132.82, 125.57, 127.53, 123.62, 119.22, 123.28, 137.77, 141.22],
    'ORCL': [137.1, 132.6, 137.79, 137.3, 138.07, 142.3, 142.48, 144.77, 143.56, 135.69, 141.4, 137.39, 143.2, 130.55, 134.47, 128.23, 129.59, 131.14, 129.13, 125.54, 126.16, 126.06, 130.53, 144.54, 139.56, 130.67, 119.22, 126.19, 123.73, 115.16, 116.1, 119.79, 117.98, 128.38, 127.11, 125.35, 119.09, 115.0, 113.89, 110.57, 101.19, 113.68, 109.5, 103.88, 107.13, 110.44, 109.23, 107.19, 107.69, 97.52, 94.8, 97.18, 99.35, 96.76, 97.18, 98.6, 108.32, 112.42, 120.01, 120.46],
    'PANW': [374.74, 392.09, 388.41, 397.31, 396.25, 403.24, 406.76, 419.91, 405.57, 398.5, 418.78, 403.83, 397.03, 375.04, 370.27, 342.0, 346.95, 340.28, 347.25, 354.92, 380.55, 390.46, 401.7, 394.49, 380.57, 365.87, 351.72, 350.2, 348.04, 314.67, 313.84, 330.89, 326.36, 334.47, 322.66, 322.24, 316.09, 309.29, 339.92, 361.73, 343.32, 353.43, 352.99, 356.14, 366.76, 403.96, 397.57, 404.58, 461.91, 466.61, 455.14, 471.11, 455.87, 439.12, 439.82, 430.13, 439.64, 455.27, 465.99, 487.45],
    'PEP': [128.63, 128.5, 128.69, 126.72, 125.6, 125.89, 125.65, 125.71, 123.73, 128.34, 125.97, 126.68, 127.3, 129.27, 128.38, 131.49, 133.57, 134.02, 134.7, 138.83, 135.77, 135.46, 133.5, 132.63, 133.79, 137.34, 140.42, 137.27, 142.42, 142.71, 141.34, 141.88, 143.61, 143.94, 142.26, 145.44, 146.43, 142.02, 141.87, 139.0, 140.54, 140.21, 142.68, 143.93, 144.6, 142.19, 141.28, 141.37, 139.51, 138.17, 137.65, 137.1, 136.46, 134.17, 133.97, 138.81, 137.36, 136.1, 136.47, 139.37],
    'PG': [146.23, 149.03, 148.32, 145.28, 143.95, 144.91, 145.94, 148.41, 147.82, 150.59, 151.23, 153.2, 153.04, 156.53, 157.08, 159.35, 157.69, 159.32, 156.84, 165.59, 161.02, 159.92, 159.23, 158.26, 160.59, 161.57, 163.56, 162.06, 167.32, 167.1, 165.4, 168.32, 168.66, 167.67, 168.03, 169.8, 173.02, 171.72, 170.29, 167.85, 169.37, 169.6, 172.47, 173.23, 172.86, 172.96, 172.02, 174.32, 175.15, 175.88, 176.77, 177.08, 176.53, 173.73, 173.06, 172.72, 171.84, 172.78, 171.9, 174.28],
    'PLD': [133.05, 132.44, 132.61, 129.84, 128.18, 128.91, 128.08, 128.68, 127.3, 129.29, 129.49, 132.47, 133.55, 130.46, 126.94, 125.75, 124.09, 127.47, 127.6, 126.66, 126.45, 126.31, 126.47, 125.22, 128.02, 127.98, 129.65, 129.08, 131.36, 128.55, 126.96, 130.55, 130.1, 130.03, 128.55, 128.67, 127.6, 125.56, 125.22, 123.36, 122.5, 125.14, 127.32, 127.03, 126.95, 126.68, 128.1, 127.99, 127.94, 128.37, 127.59, 128.08, 127.3, 124.54, 125.28, 127.13, 127.22, 125.66, 129.06, 128.86],
    'PLTR': [189.67, 187.48, 186.97, 187.05, 190.04, 188.75, 189.4, 192.07, 194.12, 198.78, 209.05, 209.0, 208.67, 200.97, 200.5, 186.03, 194.15, 192.6, 201.72, 196.19, 196.75, 198.84, 198.73, 196.81, 196.42, 184.11, 178.34, 175.4, 171.7, 154.99, 160.38, 169.2, 168.82, 172.4, 171.58, 167.99, 160.39, 156.56, 156.67, 153.68, 143.49, 159.36, 161.18, 163.59, 172.17, 168.39, 180.55, 183.84, 181.77, 177.92, 177.56, 184.42, 188.41, 180.87, 179.83, 175.89, 177.96, 182.96, 194.8, 204.26],
    'PM': [190.48, 193.76, 193.9, 190.82, 188.18, 187.46, 189.53, 190.4, 192.69, 200.5, 201.19, 202.0, 199.29, 205.58, 199.9, 205.2, 201.05, 199.9, 197.46, 201.74, 199.47, 201.87, 202.62, 202.64, 208.5, 208.79, 208.29, 208.03, 211.28, 201.5, 197.88, 193.12, 194.25, 196.35, 196.66, 198.96, 196.04, 194.38, 192.73, 186.43, 184.09, 182.5, 183.95, 184.32, 187.8, 182.96, 179.74, 185.55, 188.05, 190.62, 188.94, 188.61, 187.47, 181.91, 179.46, 181.98, 180.5, 177.11, 178.92, 180.94],
    'PSX': [255.75, 253.55, 252.25, 255.31, 264.23, 264.58, 269.72, 269.79, 271.62, 281.6, 278.18, 281.47, 292.73, 297.29, 289.2, 293.17, 290.55, 291.03, 290.07, 284.63, 283.18, 288.85, 268.53, 273.76, 273.61, 282.83, 275.04, 271.94, 259.63, 247.04, 245.72, 253.02, 250.7, 258.68, 262.91, 264.9, 260.62, 256.93, 244.83, 242.71, 239.33, 237.22, 236.95, 236.08, 242.12, 245.92, 250.83, 252.79, 251.23, 251.83, 250.15, 247.11, 249.67, 246.03, 236.42, 234.33, 229.95, 234.98, 241.44, 246.47],
    'RTX': [189.4, 187.66, 186.94, 185.65, 185.01, 184.68, 184.33, 183.29, 180.26, 184.32, 185.97, 186.66, 183.02, 186.47, 186.95, 193.92, 192.11, 193.34, 191.6, 194.71, 191.01, 197.48, 194.6, 195.84, 199.4, 199.8, 202.79, 203.82, 198.43, 191.88, 189.53, 196.31, 200.27, 201.29, 198.36, 198.58, 194.89, 198.0, 197.45, 193.44, 190.17, 194.77, 195.33, 196.19, 198.48, 199.02, 200.21, 203.76, 205.49, 206.26, 203.16, 203.59, 205.62, 204.72, 206.04, 205.13, 199.65, 196.61, 196.59, 201.7],
    'SHW': [329.1, 332.79, 330.44, 323.27, 320.78, 319.51, 318.46, 321.16, 315.0, 321.03, 319.36, 320.21, 324.1, 324.54, 336.92, 335.2, 331.61, 336.01, 337.27, 345.63, 337.06, 335.16, 326.01, 320.8, 330.1, 332.61, 352.37, 340.87, 363.5, 349.01, 344.1, 357.93, 355.34, 355.76, 351.39, 349.89, 350.54, 344.15, 346.6, 339.83, 339.74, 349.47, 352.56, 361.02, 363.24, 359.56, 355.83, 358.43, 360.52, 362.5, 360.26, 354.73, 359.14, 344.7, 351.96, 343.46, 335.23, 334.95, 336.5, 340.77],
    'SO': [82.88, 82.35, 83.45, 82.89, 83.47, 83.72, 83.79, 85.44, 85.44, 86.15, 86.17, 87.04, 88.11, 89.38, 89.18, 91.18, 89.27, 90.71, 90.39, 93.82, 92.89, 92.57, 92.65, 91.52, 92.99, 93.71, 94.61, 93.75, 93.12, 93.34, 92.34, 93.57, 93.65, 93.84, 92.47, 93.59, 94.64, 93.6, 94.41, 93.29, 93.13, 93.11, 94.11, 95.0, 95.04, 94.4, 94.08, 95.89, 96.15, 95.82, 95.52, 95.31, 94.54, 93.93, 92.47, 92.4, 91.5, 90.74, 91.7, 91.78],
    'SPG': [204.82, 204.53, 204.28, 200.76, 200.81, 200.95, 201.4, 201.74, 197.59, 199.61, 199.42, 201.41, 200.65, 198.7, 203.39, 205.44, 202.49, 206.99, 205.55, 212.04, 211.63, 212.69, 212.28, 211.24, 215.72, 217.75, 221.73, 222.08, 228.5, 226.55, 228.42, 233.01, 234.48, 234.75, 233.61, 232.97, 232.78, 230.24, 231.38, 225.22, 224.35, 227.07, 229.83, 233.98, 235.27, 233.24, 232.45, 230.68, 230.54, 232.59, 230.74, 231.0, 231.85, 226.16, 227.78, 225.96, 220.03, 218.79, 221.94, 221.65],
    'TJX': [130.06, 130.25, 133.8, 132.31, 133.59, 132.68, 134.41, 137.03, 138.8, 138.75, 138.76, 141.92, 141.49, 142.83, 144.58, 147.33, 147.36, 146.99, 145.52, 147.38, 145.06, 143.7, 140.2, 138.39, 141.39, 140.31, 141.0, 137.63, 144.76, 138.59, 135.3, 138.13, 136.92, 136.44, 135.98, 134.37, 131.09, 129.85, 140.3, 139.41, 139.62, 139.25, 143.86, 146.09, 143.77, 138.75, 136.33, 136.62, 137.53, 138.83, 137.27, 136.87, 137.61, 133.01, 135.14, 138.39, 136.29, 139.82, 138.8, 140.01],
    'TMO': [675.0, 678.6, 679.61, 675.05, 652.51, 654.8, 676.76, 656.58, 662.06, 651.98, 658.02, 662.24, 663.04, 673.2, 696.49, 690.0, 679.38, 687.37, 694.02, 676.54, 673.82, 684.89, 693.02, 704.15, 709.18, 697.0, 682.65, 698.34, 706.16, 676.94, 694.76, 721.63, 718.2, 717.71, 699.44, 700.22, 691.33, 686.79, 692.74, 688.75, 669.54, 688.08, 695.62, 685.52, 683.04, 687.9, 676.96, 702.5, 694.51, 705.92, 709.34, 714.15, 696.4, 673.88, 671.34, 672.39, 662.67, 698.45, 712.05, 712.39],
    'TMUS': [165.43, 166.45, 162.98, 163.08, 161.73, 163.64, 164.64, 165.93, 167.65, 171.31, 148.58, 151.87, 153.73, 157.79, 157.03, 159.1, 156.09, 157.75, 153.75, 158.79, 146.54, 146.93, 146.83, 148.08, 147.29, 156.44, 160.15, 154.41, 159.17, 160.59, 162.01, 168.71, 169.08, 172.16, 171.03, 169.95, 170.01, 167.9, 164.02, 162.53, 165.6, 166.36, 167.3, 166.25, 170.19, 169.1, 170.31, 173.62, 168.72, 168.17, 168.87, 165.34, 163.15, 161.43, 158.27, 157.69, 155.86, 154.07, 156.48, 164.96],
    'TSLA': [372.11, 357.45, 352.84, 354.81, 354.11, 370.59, 378.73, 380.68, 377.81, 375.0, 382.7, 378.03, 375.23, 367.16, 362.44, 354.72, 368.06, 373.71, 386.47, 374.58, 372.22, 391.62, 407.46, 404.22, 403.3, 399.81, 403.82, 398.5, 385.19, 343.69, 358.22, 378.05, 379.78, 390.84, 397.45, 390.22, 379.74, 380.11, 383.72, 374.41, 345.82, 385.46, 384.68, 380.14, 400.0, 413.73, 424.46, 424.59, 424.76, 410.65, 368.12, 364.7, 349.02, 347.87, 349.17, 362.57, 366.18, 363.56, 376.03, 393.33],
    'TXN': [278.07, 278.31, 281.69, 280.09, 281.31, 293.8, 294.9, 297.23, 288.98, 288.2, 283.74, 281.74, 287.85, 280.65, 279.12, 276.48, 276.15, 277.78, 284.65, 279.5, 284.69, 298.12, 308.91, 309.83, 312.94, 300.84, 302.02, 312.49, 311.49, 278.15, 277.36, 295.73, 300.52, 309.81, 312.48, 303.6, 294.21, 295.86, 292.43, 285.75, 263.75, 291.19, 258.44, 270.19, 281.85, 284.44, 295.0, 284.85, 294.63, 282.19, 274.31, 276.17, 284.52, 269.79, 275.85, 261.85, 259.04, 273.26, 290.88, 299.9],
    'UNH': [376.59, 377.83, 374.94, 367.08, 365.2, 371.9, 378.58, 376.32, 375.98, 370.95, 379.3, 378.52, 377.76, 395.62, 406.67, 401.43, 406.88, 419.26, 417.0, 424.98, 418.09, 410.7, 410.39, 407.1, 410.91, 406.97, 400.44, 404.44, 409.38, 395.72, 394.15, 397.62, 405.12, 402.94, 405.13, 407.46, 412.02, 389.68, 349.91, 330.48, 339.85, 336.08, 341.88, 346.19, 351.41, 355.13, 350.6, 359.25, 362.97, 362.16, 358.6, 361.58, 359.68, 346.02, 341.69, 339.82, 337.76, 338.88, 349.16, 347.28],
    'UNP': [273.79, 274.1, 274.15, 272.13, 272.42, 278.28, 277.06, 276.61, 274.68, 278.2, 278.34, 281.57, 282.36, 286.43, 288.71, 289.04, 287.01, 287.61, 287.87, 298.09, 292.87, 296.97, 299.88, 297.8, 301.93, 304.0, 307.0, 303.43, 308.53, 297.95, 290.16, 297.01, 300.62, 302.11, 304.2, 302.44, 303.71, 297.03, 300.9, 290.63, 287.29, 288.89, 290.83, 298.38, 297.89, 299.06, 302.67, 303.54, 301.96, 302.24, 299.25, 294.0, 293.05, 284.58, 286.6, 284.2, 279.53, 275.75, 278.78, 281.92],
    'V': [367.38, 367.74, 365.88, 359.33, 359.85, 360.66, 369.71, 370.64, 372.1, 375.1, 385.45, 389.27, 396.06, 391.43, 399.75, 402.61, 402.92, 406.57, 407.85, 414.34, 407.92, 404.16, 401.86, 400.6, 410.54, 413.59, 425.51, 420.42, 436.57, 422.59, 422.65, 422.16, 423.0, 425.55, 420.31, 425.76, 426.46, 416.77, 415.22, 402.25, 401.87, 409.4, 416.78, 424.39, 429.56, 428.75, 424.97, 433.11, 430.33, 430.97, 433.56, 437.47, 439.72, 430.51, 429.4, 428.69, 417.06, 418.96, 423.64, 428.21],
    'VLO': [387.18, 389.57, 387.72, 387.61, 408.46, 406.3, 419.33, 419.22, 424.1, 443.8, 433.75, 436.0, 456.46, 459.78, 444.06, 444.71, 433.31, 433.42, 436.75, 426.28, 419.28, 426.76, 387.34, 388.48, 384.57, 399.66, 381.46, 387.65, 365.34, 351.23, 346.45, 356.75, 350.71, 363.71, 374.95, 379.83, 369.73, 363.77, 343.7, 338.46, 334.18, 329.4, 324.67, 323.0, 329.39, 339.65, 351.43, 356.72, 356.86, 356.38, 350.93, 346.19, 347.56, 345.05, 332.46, 331.09, 327.2, 333.48, 347.49, 357.36],
    'VZ': [47.08, 46.68, 45.98, 45.87, 45.98, 45.92, 45.85, 45.98, 45.77, 46.35, 41.65, 42.78, 43.53, 44.42, 44.4, 44.79, 44.15, 44.54, 43.56, 45.2, 44.66, 43.1, 43.93, 43.18, 43.66, 44.73, 45.05, 45.24, 46.17, 46.12, 45.69, 46.06, 46.31, 46.6, 46.55, 46.36, 46.34, 45.93, 46.13, 45.74, 46.48, 46.45, 47.16, 47.28, 47.54, 47.25, 46.8, 47.82, 47.43, 48.45, 48.72, 49.03, 48.4, 48.01, 47.93, 48.54, 47.8, 47.83, 48.47, 50.11],
    'WELL': [231.37, 232.96, 232.9, 230.24, 226.94, 227.71, 224.16, 225.78, 221.12, 223.04, 225.47, 230.29, 230.14, 232.17, 234.63, 234.85, 233.51, 238.08, 234.19, 237.4, 237.32, 240.61, 226.72, 227.2, 233.17, 234.6, 239.0, 241.17, 247.99, 245.43, 245.01, 247.35, 247.66, 247.35, 244.93, 244.46, 244.65, 245.76, 247.25, 243.19, 240.34, 240.93, 245.14, 246.18, 249.69, 245.35, 241.99, 245.24, 250.74, 254.11, 254.49, 254.4, 252.41, 250.76, 251.32, 253.83, 251.38, 253.16, 254.45, 253.47],
    'WFC': [82.97, 80.81, 80.48, 80.05, 80.25, 80.45, 81.44, 81.51, 80.26, 82.03, 83.55, 83.32, 80.74, 80.9, 82.75, 83.87, 81.8, 82.2, 82.42, 83.01, 82.39, 82.65, 82.66, 83.67, 84.81, 83.4, 85.89, 85.53, 87.43, 84.8, 83.94, 85.49, 85.76, 85.8, 85.76, 86.05, 84.84, 82.69, 80.92, 80.61, 78.62, 80.0, 81.19, 80.94, 82.28, 81.39, 81.49, 81.86, 81.06, 80.59, 79.85, 79.4, 79.37, 76.81, 75.61, 73.94, 73.23, 74.24, 76.95, 78.4],
    'WMT': [107.98, 108.73, 106.8, 103.92, 104.26, 104.26, 105.07, 107.2, 108.16, 110.56, 111.35, 113.08, 112.28, 116.16, 117.87, 118.81, 118.7, 117.85, 117.8, 121.12, 119.89, 120.29, 119.32, 118.77, 121.25, 123.51, 127.69, 124.86, 129.17, 127.72, 125.52, 125.66, 125.55, 125.67, 126.19, 128.09, 128.41, 127.52, 127.36, 126.04, 127.95, 129.58, 132.31, 131.94, 133.13, 130.03, 127.35, 126.64, 126.04, 126.76, 125.72, 126.31, 126.22, 124.62, 124.17, 122.6, 120.36, 119.43, 120.12, 121.78],
    'XOM': [160.59, 162.52, 161.35, 162.75, 163.82, 164.01, 164.0, 164.48, 164.05, 168.5, 168.94, 172.15, 174.08, 177.01, 174.68, 178.98, 178.28, 177.86, 178.09, 178.23, 183.21, 184.54, 179.91, 182.02, 183.29, 187.25, 179.67, 177.46, 169.27, 165.3, 165.87, 164.73, 164.47, 166.71, 169.78, 170.59, 166.87, 167.21, 160.58, 158.93, 159.99, 156.9, 158.23, 158.08, 160.18, 161.5, 162.11, 163.06, 161.37, 162.3, 162.15, 162.74, 163.31, 161.01, 152.54, 151.23, 146.63, 146.9, 150.13, 154.31],
}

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
        capture516(ticker.ticker,f)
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
    baseline=("2026-12-18" if symbol in ("BRO","MKC","PEP","MCD") else "2026-12-17" if symbol in ("DELL","MS") else SAVED_DAY59,SAVED59.get(symbol))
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
        label,why="우선 검토","낙폭과 이익·전망이 검토 기준을 충족했어요. 일회성 이익과 사업 변화를 살펴보세요."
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
    if total is not None and data.get("ticker")=="MKC" and str(data.get("when",""))<"2027-04-01":
        label="일회성 이익 확인"
        why="이익 유지 점수에는 보고된 EPS가 사용돼요. 조정 실적과 함께 비교하세요."
    boxes=[]
    for (name,val,pts,limit),color in zip(parts,["#23b4a1","#739ee5","#a58bea"]):
        value="—" if val is None else f"{val:+.1f}%"
        credit="—" if pts is None else str(pts)
        width=100*(pts or 0)/limit
        boxes.append(f'<div class="item59"><span class="sub">{name}</span>'
          f'<div class="band"><span class="value59">{value}</span><span class="sub">{credit}/{limit}점</span></div>'
          f'<div class="rail59"><div style="width:{width:.2f}%;background:{color}"></div></div></div>')
    tally=(f'<span class="tally59" style="color:{ink517(total)}">{total}<small> / 100</small></span>' if total is not None else "")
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





back513=st.components.v2.component("timing_return_513",
    html='<button type="button" class="return512">↑ 목록으로</button>',
    css="""button{font:inherit;font-size:14px;color:inherit;cursor:pointer;background:transparent;
                   padding:8px 2px;border:0;scroll-margin-top:72px}
           button:hover{text-decoration:underline}""",
    js="""export default function({parentElement,data}){
      const b=parentElement.querySelector('button');
      b.onclick=()=>{b.blur();document.getElementById(data.id||'list512')?.scrollIntoView({block:'start'})};
      if(data.focus)requestAnimationFrame(()=>b.scrollIntoView({block:'start'}));
    }""")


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
        if force or age59(day)>1 or not saved or not read_line516(symbol):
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
                    line=read_line516(symbol)
                    if q.get("price") and (not line or line[1]<q["when"]):
                        fresh_line516(symbol)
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


# V5.24. Values in USD by company, independent of SPY's free-float weights.
CAP_URL511="https://www.slickcharts.com/sp500"
CAP_DAY511="2026-12-19"
CAP_MAP516={
    'AAPL': 4908389792320.0,
    'GOOGL': 3449724393051.3203,
    'NVDA': 3389280000000.0,
    'MSFT': 3357753866686.8,
    'AMZN': 2858777505340.28,
    'AVGO': 1866727958708.25,
    'META': 1821219643112.3801,
    'TSLA': 1554738282900.18,
    'BRK-B': 1224084246477.6099,
    'LLY': 1171329715765.0,
    'WMT': 964311264178.4401,
    'MU': 915176981973.81,
    'AMD': 848783828457.3201,
    'JPM': 807916080923.0701,
    'V': 798954240266.9199,
    'XOM': 629464815333.64,
    'JNJ': 611721611693.26,
    'MA': 570446119447.2,
    'CSCO': 516342438658.48,
    'ABBV': 504071141982.02,
    'PLTR': 492163954039.24,
    'COST': 462005717020.0,
    'PG': 403943246162.04,
    'KO': 401711640042.3,
    'PANW': 400196450000.0,
    'CVX': 391362951801.01996,
    'ORCL': 375559111221.16,
    'GE': 350760976064.24,
    'MRK': 335322718481.76,
    'HD': 331486516453.39996,
    'BAC': 321273731319.36,
    'INTC': 312522000000.0,
    'UNH': 311170732348.07996,
    'ANET': 285781608177.0,
    'PM': 282023149511.26,
    'TXN': 274039717768.4,
    'RTX': 272182158531.59998,
    'TMO': 263951799204.52,
    'CRWD': 262946396367.93997,
    'MS': 262919608531.65002,
    'IBM': 261401512246.9,
    'CAT': 261336608713.14,
    'AMAT': 260506296639.18,
    'AMGN': 257225049954.6,
    'NFLX': 252662232811.59,
    'LRCX': 246311537780.0,
    'GS': 237358587042.36,
    'WFC': 235345064852.80002,
    'LIN': 226856249392.84998,
    'DELL': 220886264846.0,
    'DIS': 220540790732.16,
    'GEV': 216415849785.56,
    'VZ': 207685822616.96,
    'AXP': 202654230879.96002,
    'MCD': 199454768654.40002,
    'KLAC': 199118719316.69998,
    'GILD': 194187413407.84,
    'APH': 194133314600.56,
    'PEP': 189925225992.04,
    'WELL': 185948091974.61,
    'C': 182800787078.36,
    'ABT': 181732632192.93002,
    'QCOM': 180669500000.0,
    'ADI': 177214645032.94998,
    'TMUS': 174737603312.16,
    'NEE': 172482449469.75998,
    'BLK': 170840174886.50998,
    'DE': 167903832814.76,
    'UNP': 167531077278.72,
    'DHR': 164042280133.55,
    'APP': 162914374056.28,
    'SCHW': 160138994869.9,
    'T': 159115502487.46,
    'MRVL': 157676145600.0,
    'COP': 153478913749.17,
    'TJX': 153190981171.41,
    'PFE': 146999227774.07,
    'ISRG': 144720285827.82,
    'STX': 140851809649.13,
    'FTNT': 139462603036.62,
    'LMT': 138870749382.4,
    'WDC': 136665425511.90001,
    'CB': 135470008952.32,
    'SPGI': 133739567000.0,
    'VRTX': 133097137343.04001,
    'ACN': 131232330071.25,
    'PGR': 130606416000.0,
    'ETN': 130279589999.99998,
    'MO': 127069945936.85,
    'CRM': 125497360000.0,
    'BA': 123891623619.6,
    'ADP': 122778078540.64,
    'PLD': 122483105180.00002,
    'LOW': 122420655271.2,
    'MCK': 122265143476.08,
    'UBER': 122166761528.09999,
    'SBUX': 119573688000.0,
    'PH': 118491897293.55,
    'MDT': 114312310573.49998,
    'BKNG': 113949906597.54,
    'BMY': 112383838988.37999,
    'CME': 111775593295.51999,
    'SYK': 110533633011.40001,
    'NEM': 110279180792.20001,
    'ABNB': 108325154860.89,
    'SO': 106855877241.62,
    'REGN': 106540949984.1,
    'SNDK': 105089233414.4,
    'EQIX': 104364373550.58,
    'MAR': 103766546859.09001,
    'COF': 102832092505.34999,
    'HCA': 102411637050.0,
    'CVS': 101091255593.88,
    'VLO': 99662129184.0,
    'GD': 99285595160.78,
    'PWR': 99147068181.45,
    'MRSH': 98664467709.23001,
    'ICE': 98532326619.72,
    'MPC': 97969887166.8,
    'DUK': 97837797107.56,
    'MRNA': 97416545941.0,
    'CEG': 96224699289.68001,
    'GLW': 96149591451.72,
    'PSX': 96141135062.14,
    'MMM': 95817164906.82,
    'HWM': 95589628586.2,
    'BNY': 94616256678.90001,
    'CMCSA': 94527788637.7,
    'WM': 93988965094.92,
    'UPS': 93576483982.8,
    'MSI': 92319165417.2,
    'AMT': 91945762414.3,
    'SNPS': 91619662000.0,
    'WMB': 90152103428.76,
    'BX': 89877873137.13,
    'EMR': 89158472000.0,
    'CTAS': 89139387627.57,
    'CDNS': 88989341070.0,
    'CSX': 88722755847.3,
    'RCL': 86989568937.75,
    'TT': 86748222053.1,
    'MNST': 86717778144.59999,
    'JCI': 85462440409.04,
    'ECL': 84706880425.7,
    'NOW': 82504022330.0,
    'SHW': 82325967295.44,
    'KKR': 82290950616.15999,
    'USB': 81650142430.0,
    'MCO': 81258297124.14,
    'ELV': 80111363823.89,
    'MDLZ': 79887060098.69,
    'ADBE': 79821028000.0,
    'NOC': 79651297047.62999,
    'PNC': 78994533811.81,
    'HLT': 78007801819.45,
    'TRV': 77934947373.69,
    'ITW': 77777014000.0,
    'CL': 75676432837.6,
    'TGT': 75530971049.37001,
    'MPWR': 74989090560.0,
    'DASH': 74844056742.76999,
    'RSG': 73954322162.28,
    'VRT': 73858439352.01,
    'DDOG': 73334961740.40001,
    'EOG': 73334408642.56,
    'INTU': 73181248878.08,
    'FCX': 73023894770.26,
    'KMI': 72467576399.37,
    'HON': 72199062845.0,
    'AJG': 71921843350.0,
    'GM': 71786055897.29999,
    'SPG': 71475522268.15001,
    'NSC': 71304566970.7,
    'FDX': 70531477149.48001,
    'TDG': 69247206966.0,
    'ORLY': 69160662246.59,
    'NXPI': 68959176986.92,
    'URI': 68337338175.600006,
    'AON': 67892417891.759995,
    'AEP': 67521264920.0,
    'APO': 67380166486.08,
    'CI': 67119372337.92,
    'COR': 67000354919.61,
    'GWW': 66815024591.52,
    'SLB': 66155647254.66,
    'HOOD': 65861931999.78,
    'TRGP': 65553192783.240005,
    'DLR': 65393629049.4,
    'BSX': 65240789722.21999,
    'APD': 64429884208.08,
    'HPE': 63589120000.0,
    'ALL': 63406458855.04,
    'ROST': 63382556898.57,
    'KMB': 63104232538.62,
    'BE': 62936439387.43,
    'LITE': 62680505707.66,
    'NDAQ': 62300118427.26,
    'CAH': 61990850871.0,
    'TEL': 61467428796.8,
    'EW': 60892500000.0,
    'PSA': 60546619648.450005,
    'NUE': 59983614238.82001,
    'FAST': 59843245614.079994,
    'CMI': 59353880000.0,
    'COHR': 57775855964.45999,
    'CVNA': 57571376926.7,
    'D': 57506030179.64,
    'CRH': 57101369579.13,
    'OKE': 56576622216.38,
    'KEYS': 56539321999.99999,
    'BDX': 56370414560.85,
    'AFL': 56202200227.799995,
    'MET': 56132452212.759995,
    'IDXX': 55995762123.450005,
    'O': 55290968370.72,
    'AME': 55036319520.0,
    'PCAR': 54551217137.69,
    'HONA': 54329745735.32,
    'DAL': 53718545827.0,
    'GRMN': 52902567112.920006,
    'A': 52023765020.700005,
    'HUM': 51854578187.5,
    'SRE': 51021328098.0,
    'VMRK': 50919760377.4,
    'TFC': 50456362145.200005,
    'OXY': 50134722514.3,
    'XEL': 50040531966.079994,
    'ETR': 49292645802.36,
    'LHX': 49158855519.33,
    'KDP': 47568132366.44,
    'WAT': 47500464055.86,
    'VST': 47467740364.380005,
    'VTR': 47440442200.0,
    'WAB': 47424309766.08,
    'FANG': 47416657793.85,
    'F': 47359559146.759995,
    'NKE': 47158555320.75,
    'BKR': 46873303925.600006,
    'AZO': 46673872800.0,
    'DVN': 46648506708.3,
    'ADSK': 46334080000.0,
    'FERG': 46299038759.61,
    'PYPL': 45993549960.259995,
    'MSCI': 45458985000.0,
    'CMG': 45197556749.99999,
    'ROP': 45100199402.31,
    'EXC': 44945563072.98,
    'LYV': 44916690199.51,
    'P': 44724664156.84,
    'XYZ': 44643949700.0,
    'VYLR': 44629226646.399994,
    'YUM': 44437046532.05,
    'EBAY': 44374120000.0,
    'IQV': 44316368000.00001,
    'VEEV': 44304429463.71,
    'RKT': 44242807448.35,
    'BIIB': 44159813419.020004,
    'ROK': 43700415654.95,
    'ED': 42671314364.399994,
    'FIX': 42591139811.520004,
    'SKYD': 42119256772.799995,
    'STT': 42085031691.240005,
    'FITB': 42046637445.450005,
    'CCL': 42019066531.25,
    'CIEN': 41623115553.63,
    'AMP': 40806201053.450005,
    'CARR': 40245300533.14,
    'KR': 40087080000.0,
    'TTWO': 39316704614.88,
    'OKTA': 39171104647.92,
    'PAYX': 39090215740.13,
    'WDAY': 39034380000.0,
    'EL': 38997627409.799995,
    'CBRE': 38811389526.17999,
    'MLM': 38776642761.4,
    'SYY': 38722017666.96,
    'NTAP': 38712257406.78,
    'CBOE': 38674174812.15,
    'AIG': 38613327633.44,
    'TER': 38325503875.479996,
    'CCI': 38306071445.67,
    'WEC': 37712390673.27,
    'PRU': 36923950000.0,
    'IBKR': 36869056124.630005,
    'FOXA': 36700276572.0,
    'PEG': 36625927686.99,
    'AXON': 35896353776.72,
    'SN': 35653427983.020004,
    'VMC': 35479532017.68,
    'ILMN': 35300664000.0,
    'GEHC': 35230579791.520004,
    'MCHP': 35107866177.770004,
    'DHI': 34947983923.4,
    'ODFL': 34808378340.84,
    'UAL': 34705217137.5,
    'HSY': 33917450447.64,
    'RMD': 33873035838.219997,
    'IRM': 33375254059.16,
    'HIG': 33242159381.07,
    'MTD': 33148354452.75,
    'FLEX': 32811814003.24,
    'ZTS': 32639376088.51,
    'ACGL': 32614383413.84,
    'EXR': 32537334454.589996,
    'PCG': 32419765228.16,
    'JBL': 32122763644.8,
    'IR': 32057971067.440002,
    'WTW': 31825665987.84,
    'LH': 30886044000.0,
    'CNC': 30867489800.0,
    'DG': 30838682306.79,
    'TDY': 30659793357.83,
    'AWK': 30634243141.460003,
    'STLD': 30435964392.87,
    'CPAY': 30162076712.23,
    'EME': 30087868788.88,
    'DGX': 29904284232.13,
    'ECHO': 29691410936.2,
    'VRSN': 29661099000.0,
    'AEE': 29554769039.52,
    'DXCM': 29519065476.300003,
    'EQT': 29357034656.04,
    'ADM': 29273789499.92,
    'ARES': 29202388550.89,
    'RJF': 28975032391.2,
    'CASY': 28614836085.0,
    'CPRT': 28182799436.4,
    'NTRS': 28120350559.559998,
    'DLTR': 28099875648.239998,
    'VLTO': 28070723580.8,
    'DTE': 28033322118.269997,
    'ON': 27950626310.2,
    'EXPE': 27859032724.8,
    'KHC': 27808141941.539997,
    'DRI': 27761952872.88,
    'ATO': 27742638896.190002,
    'CINF': 27105317908.68,
    'MTB': 27086158327.72,
    'WRB': 26905172497.920002,
    'CTSH': 26692186676.75,
    'ULTA': 26676747749.94,
    'HBAN': 26663573330.73,
    'VRSK': 26543742541.47,
    'HPQ': 26441535870.45,
    'CNP': 26362721930.620003,
    'DOV': 26350152871.570004,
    'ES': 26295664576.74,
    'WST': 26250368195.879997,
    'OTIS': 26151005137.969997,
    'FE': 26147977612.52,
    'TWLO': 26136125345.12,
    'CHD': 26060298861.32,
    'FISV': 26054376848.399998,
    'VICI': 25853489512.32,
    'FFIV': 25843291251.0,
    'EXPD': 25751122932.05,
    'PPG': 25606728000.0,
    'COIN': 24800389364.06,
    'PPL': 24712711094.75,
    'EIX': 24510945977.7,
    'HAL': 24317514454.8,
    'Q': 24184225739.95,
    'STE': 24154400154.8,
    'BRO': 24107362131.72,
    'INCY': 23919742936.199997,
    'TPR': 23804043160.48,
    'OMC': 23544008013.72,
    'GPN': 23242963192.3,
    'CDW': 23227015010.3,
    'RL': 23129453817.15,
    'STZ': 23107567241.000004,
    'HUBB': 23004374239.0,
    'CFG': 22934160036.59,
    'VTRS': 22631016350.46,
    'NRG': 22503780152.0,
    'LVS': 22120211892.24,
    'XYL': 21690465711.36,
    'BR': 21660975256.36,
    'CMS': 21615077592.56,
    'TSN': 21526244771.68,
    'PTC': 21358131887.4,
    'WSM': 21324962062.8,
    'CHTR': 21049275784.11,
    'PHM': 20978526485.84,
    'L': 20855487969.899998,
    'RDDT': 20823227951.04,
    'LUV': 20651428388.4,
    'JBHT': 20577100694.280003,
    'RF': 20482686314.2,
    'NI': 20467460954.14,
    'DD': 20432510549.46,
    'PKG': 20367930451.210003,
    'PFG': 20339294244.59,
    'TROW': 20080369696.77,
    'BBY': 20015850277.28,
    'SW': 20010704134.399998,
    'IFF': 19856029534.899998,
    'SBAC': 19652825389.855,
    'ZBH': 19625628185.600002,
    'EFX': 19613248534.140003,
    'SYF': 19475259569.16,
    'FTV': 19186161633.76,
    'EXE': 19169459884.0,
    'EVRG': 19116167478.64,
    'SWKS': 19027921312.399998,
    'GEN': 18984834560.0,
    'KEY': 18912597662.79,
    'TPL': 18828708965.34,
    'AMCR': 18727842729.5,
    'DOW': 18545854457.34,
    'TSCO': 18388623047.4,
    'FDXF': 18095063611.32,
    'NDSN': 18078343222.62,
    'LNT': 17981543333.16,
    'ROL': 17788064868.8,
    'RVTY': 17644505543.850002,
    'SNA': 17567536335.14,
    'ESS': 17393646909.9,
    'AKAM': 17187790784.75,
    'SMCI': 17179465184.019999,
    'IEX': 16970535143.039999,
    'LDOS': 16960922723.91,
    'J': 16940731424.849998,
    'BG': 16722148111.29,
    'CHRW': 16602732449.519999,
    'CRL': 16563151643.220001,
    'HST': 16464300193.890001,
    'KIM': 16406224151.25,
    'BALL': 16226574728.28,
    'TYL': 16213536291.960001,
    'FSLR': 16069506886.009998,
    'GIS': 16003186219.92,
    'BEN': 15949000000.0,
    'CF': 15937741053.45,
    'GPC': 15882011366.4,
    'HAS': 15716359125.93,
    'INVH': 15602265376.48,
    'ZBRA': 15482354875.2,
    'IP': 15437914041.0,
    'TKO': 15421076375.279999,
    'ALLE': 15291691693.199999,
    'LEN': 15230373300.779999,
    'LYB': 15189164887.04,
    'SOLV': 15032115507.6,
    'MAS': 14933822409.41,
    'SWK': 14790813600.22,
    'AIZ': 14716129951.92,
    'NWSA': 14433303241.509998,
    'EG': 14432321671.560001,
    'DOC': 13977051853.039999,
    'GNRC': 13723786662.300001,
    'WY': 13672129120.0,
    'MAA': 13571205687.0,
    'FICO': 13537549005.64,
    'APA': 13524251881.4,
    'SJM': 13423464064.01,
    'ERIE': 13336007934.72,
    'TXT': 13325002348.14,
    'BAX': 13321715841.0,
    'REG': 13316855672.16,
    'CLX': 13225661221.32,
    'AVY': 13099724090.759998,
    'TRMB': 12927012826.39,
    'NVR': 12851121473.6,
    'MKC': 12694462119.22,
    'BF-B': 12554526290.4,
    'FIS': 12469225202.36,
    'GDDY': 12363955766.95,
    'CSGP': 12255195010.880001,
    'IVZ': 12227695055.16,
    'HII': 12156769510.0,
    'DPZ': 12114959503.679998,
    'PNW': 11949226998.130001,
    'LII': 11829959608.42,
    'UDR': 11747066703.9,
    'IT': 11001387614.4,
    'COO': 10864898579.85,
    'UHS': 10800547598.78,
    'FDS': 10699740253.4,
    'JKHY': 10609195674.07,
    'GL': 10440859462.4,
    'PNR': 10328061378.58,
    'ALGN': 10183969417.439999,
    'DVA': 10148286000.0,
    'DECK': 10104435015.9,
    'HRL': 10077459850.72,
    'BXP': 10022007316.0,
    'LULU': 9783807440.16,
    'CPT': 9695751392.09,
    'ALB': 9591840526.72,
    'PODD': 9556554883.68,
    'HSIC': 9416778392.98,
    'FRT': 9363446697.15,
    'NCLH': 8960463931.95,
    'MGM': 8491033957.320001,
    'WYNN': 8385645231.469999,
    'AOS': 8175260262.16,
    'APTV': 7338090182.5,
    'MOS': 6806317253.55,
    'ARE': 6691251980.900001,
}
SECTOR_GROUPS516={
    'Information Technology': ['AAPL', 'NVDA', 'MSFT', 'AVGO', 'MU', 'AMD', 'CSCO', 'PLTR', 'PANW', 'ORCL', 'INTC', 'ANET', 'TXN', 'CRWD', 'IBM', 'AMAT', 'LRCX', 'DELL', 'KLAC', 'APH', 'QCOM', 'ADI', 'MRVL', 'STX', 'FTNT', 'WDC', 'ACN', 'CRM', 'SNDK', 'GLW', 'MSI', 'SNPS', 'CDNS', 'NOW', 'ADBE', 'MPWR', 'DDOG', 'INTU', 'NXPI', 'HPE', 'LITE', 'TEL', 'COHR', 'KEYS', 'ADSK', 'ROP', 'P', 'CIEN', 'OKTA', 'WDAY', 'NTAP', 'TER', 'MCHP', 'FLEX', 'JBL', 'TDY', 'VRSN', 'ON', 'CTSH', 'HPQ', 'TWLO', 'FFIV', 'Q', 'CDW', 'PTC', 'SWKS', 'GEN', 'AKAM', 'SMCI', 'TYL', 'FSLR', 'ZBRA', 'FICO', 'TRMB', 'GDDY', 'IT'],
    'Communication Services': ['GOOGL', 'META', 'NFLX', 'DIS', 'VZ', 'TMUS', 'APP', 'T', 'CMCSA', 'LYV', 'SKYD', 'TTWO', 'FOXA', 'ECHO', 'OMC', 'CHTR', 'RDDT', 'TKO', 'NWSA'],
    'Consumer Discretionary': ['AMZN', 'TSLA', 'HD', 'MCD', 'TJX', 'LOW', 'SBUX', 'BKNG', 'ABNB', 'MAR', 'RCL', 'HLT', 'DASH', 'GM', 'ORLY', 'ROST', 'CVNA', 'GRMN', 'F', 'NKE', 'AZO', 'CMG', 'YUM', 'EBAY', 'CCL', 'SN', 'DHI', 'EXPE', 'DRI', 'ULTA', 'TPR', 'RL', 'LVS', 'WSM', 'PHM', 'BBY', 'TSCO', 'GPC', 'HAS', 'LEN', 'NVR', 'DPZ', 'DECK', 'LULU', 'NCLH', 'MGM', 'WYNN', 'APTV'],
    'Financials': ['BRK-B', 'JPM', 'V', 'MA', 'BAC', 'MS', 'GS', 'WFC', 'AXP', 'C', 'BLK', 'SCHW', 'CB', 'SPGI', 'PGR', 'CME', 'COF', 'MRSH', 'ICE', 'BNY', 'BX', 'KKR', 'USB', 'MCO', 'PNC', 'TRV', 'AJG', 'AON', 'APO', 'HOOD', 'ALL', 'NDAQ', 'AFL', 'MET', 'TFC', 'PYPL', 'MSCI', 'XYZ', 'RKT', 'STT', 'FITB', 'AMP', 'CBOE', 'AIG', 'PRU', 'IBKR', 'HIG', 'ACGL', 'WTW', 'CPAY', 'ARES', 'RJF', 'NTRS', 'CINF', 'MTB', 'WRB', 'HBAN', 'FISV', 'COIN', 'BRO', 'GPN', 'CFG', 'L', 'RF', 'PFG', 'TROW', 'SYF', 'KEY', 'BEN', 'AIZ', 'EG', 'ERIE', 'FIS', 'IVZ', 'FDS', 'JKHY', 'GL'],
    'Health Care': ['LLY', 'JNJ', 'ABBV', 'MRK', 'UNH', 'TMO', 'AMGN', 'GILD', 'ABT', 'DHR', 'PFE', 'ISRG', 'VRTX', 'MCK', 'MDT', 'BMY', 'SYK', 'REGN', 'HCA', 'CVS', 'MRNA', 'ELV', 'CI', 'COR', 'BSX', 'CAH', 'EW', 'BDX', 'IDXX', 'A', 'HUM', 'WAT', 'IQV', 'VEEV', 'BIIB', 'ILMN', 'GEHC', 'RMD', 'MTD', 'ZTS', 'LH', 'CNC', 'DGX', 'DXCM', 'WST', 'STE', 'INCY', 'VTRS', 'ZBH', 'RVTY', 'CRL', 'SOLV', 'BAX', 'COO', 'UHS', 'ALGN', 'DVA', 'PODD', 'HSIC'],
    'Consumer Staples': ['WMT', 'COST', 'PG', 'KO', 'PM', 'PEP', 'MO', 'MNST', 'MDLZ', 'CL', 'TGT', 'KMB', 'KDP', 'VYLR', 'KR', 'EL', 'SYY', 'HSY', 'DG', 'ADM', 'CASY', 'DLTR', 'KHC', 'CHD', 'STZ', 'TSN', 'BG', 'GIS', 'SJM', 'CLX', 'MKC', 'BF-B', 'HRL'],
    'Energy': ['XOM', 'CVX', 'COP', 'VLO', 'MPC', 'PSX', 'WMB', 'EOG', 'KMI', 'SLB', 'TRGP', 'OKE', 'OXY', 'FANG', 'BKR', 'DVN', 'EQT', 'HAL', 'EXE', 'TPL', 'APA'],
    'Industrials': ['GE', 'RTX', 'CAT', 'GEV', 'DE', 'UNP', 'LMT', 'ETN', 'BA', 'ADP', 'UBER', 'PH', 'GD', 'PWR', 'MMM', 'HWM', 'WM', 'UPS', 'EMR', 'CTAS', 'CSX', 'TT', 'JCI', 'NOC', 'ITW', 'RSG', 'VRT', 'HON', 'NSC', 'FDX', 'TDG', 'URI', 'GWW', 'BE', 'FAST', 'CMI', 'AME', 'PCAR', 'HONA', 'DAL', 'LHX', 'WAB', 'FERG', 'ROK', 'FIX', 'CARR', 'PAYX', 'AXON', 'ODFL', 'UAL', 'IR', 'EME', 'CPRT', 'VLTO', 'VRSK', 'DOV', 'OTIS', 'EXPD', 'HUBB', 'XYL', 'BR', 'LUV', 'JBHT', 'DD', 'EFX', 'FTV', 'FDXF', 'NDSN', 'ROL', 'SNA', 'IEX', 'LDOS', 'J', 'CHRW', 'ALLE', 'MAS', 'SWK', 'GNRC', 'TXT', 'HII', 'LII', 'PNR', 'AOS'],
    'Materials': ['LIN', 'NEM', 'ECL', 'SHW', 'FCX', 'APD', 'NUE', 'CRH', 'MLM', 'VMC', 'STLD', 'PPG', 'PKG', 'SW', 'IFF', 'AMCR', 'DOW', 'BALL', 'CF', 'IP', 'LYB', 'AVY', 'ALB', 'MOS'],
    'Real Estate': ['WELL', 'PLD', 'EQIX', 'AMT', 'SPG', 'DLR', 'PSA', 'O', 'VMRK', 'VTR', 'CBRE', 'CCI', 'IRM', 'EXR', 'VICI', 'SBAC', 'ESS', 'HST', 'KIM', 'INVH', 'DOC', 'WY', 'MAA', 'REG', 'CSGP', 'UDR', 'BXP', 'CPT', 'FRT', 'ARE'],
    'Utilities': ['NEE', 'SO', 'DUK', 'CEG', 'AEP', 'D', 'SRE', 'XEL', 'ETR', 'VST', 'EXC', 'ED', 'WEC', 'PEG', 'PCG', 'AWK', 'AEE', 'DTE', 'ATO', 'CNP', 'ES', 'FE', 'PPL', 'EIX', 'NRG', 'CMS', 'NI', 'EVRG', 'LNT', 'PNW'],
}
EN516={
    'MMM': '3M',
    'AOS': 'A. O. Smith',
    'ABT': 'Abbott Laboratories',
    'ABBV': 'AbbVie',
    'ACN': 'Accenture',
    'ADBE': 'Adobe Inc.',
    'AMD': 'Advanced Micro Devices',
    'AFL': 'Aflac',
    'A': 'Agilent Technologies',
    'APD': 'Air Products',
    'ABNB': 'Airbnb',
    'AKAM': 'Akamai Technologies',
    'ALB': 'Albemarle Corporation',
    'ARE': 'Alexandria Real Estate Equities',
    'ALGN': 'Align Technology',
    'ALLE': 'Allegion',
    'LNT': 'Alliant Energy',
    'ALL': 'Allstate',
    'GOOGL': 'Alphabet Inc. (Class A)',
    'MO': 'Altria',
    'AMZN': 'Amazon',
    'AMCR': 'Amcor',
    'AEE': 'Ameren',
    'AEP': 'American Electric Power',
    'AXP': 'American Express',
    'AIG': 'American International Group',
    'AMT': 'American Tower',
    'AWK': 'American Water Works',
    'AMP': 'Ameriprise Financial',
    'AME': 'Ametek',
    'AMGN': 'Amgen',
    'APH': 'Amphenol',
    'ADI': 'Analog Devices',
    'AON': 'Aon plc',
    'APA': 'APA Corporation',
    'APO': 'Apollo Global Management',
    'AAPL': 'Apple Inc.',
    'AMAT': 'Applied Materials',
    'APP': 'AppLovin',
    'APTV': 'Aptiv',
    'ACGL': 'Arch Capital Group',
    'ADM': 'Archer Daniels Midland',
    'ARES': 'Ares Management',
    'ANET': 'Arista Networks',
    'AJG': 'Arthur J. Gallagher & Co.',
    'AIZ': 'Assurant',
    'T': 'AT&T',
    'ATO': 'Atmos Energy',
    'ADSK': 'Autodesk',
    'ADP': 'Automatic Data Processing',
    'AZO': 'AutoZone',
    'AVY': 'Avery Dennison',
    'AXON': 'Axon Enterprise',
    'BKR': 'Baker Hughes',
    'BALL': 'Ball Corporation',
    'BAC': 'Bank of America',
    'BAX': 'Baxter International',
    'BDX': 'Becton Dickinson',
    'BRK-B': 'Berkshire Hathaway',
    'BBY': 'Best Buy',
    'BIIB': 'Biogen',
    'BLK': 'BlackRock',
    'BX': 'Blackstone Inc.',
    'XYZ': 'Block, Inc.',
    'BE': 'Bloom Energy',
    'BNY': 'BNY Mellon',
    'BA': 'Boeing',
    'BKNG': 'Booking Holdings',
    'BSX': 'Boston Scientific',
    'BMY': 'Bristol Myers Squibb',
    'AVGO': 'Broadcom',
    'BR': 'Broadridge Financial Solutions',
    'BRO': 'Brown & Brown',
    'BF-B': 'Brown–Forman',
    'BG': 'Bunge Global',
    'BXP': 'BXP, Inc.',
    'CHRW': 'C.H. Robinson',
    'CDNS': 'Cadence Design Systems',
    'CPT': 'Camden Property Trust',
    'COF': 'Capital One',
    'CAH': 'Cardinal Health',
    'CCL': 'Carnival Corporation',
    'CARR': 'Carrier Global',
    'CVNA': 'Carvana',
    'CASY': "Casey's",
    'CAT': 'Caterpillar Inc.',
    'CBOE': 'Cboe Global Markets',
    'CBRE': 'CBRE Group',
    'CDW': 'CDW Corporation',
    'COR': 'Cencora',
    'CNC': 'Centene Corporation',
    'CNP': 'CenterPoint Energy',
    'CF': 'CF Industries',
    'CRL': 'Charles River Laboratories',
    'SCHW': 'Charles Schwab Corporation',
    'CHTR': 'Charter Communications',
    'CVX': 'Chevron Corporation',
    'CMG': 'Chipotle Mexican Grill',
    'CB': 'Chubb Limited',
    'CHD': 'Church & Dwight',
    'CIEN': 'Ciena',
    'CI': 'Cigna',
    'CINF': 'Cincinnati Financial',
    'CTAS': 'Cintas',
    'CSCO': 'Cisco',
    'C': 'Citigroup',
    'CFG': 'Citizens Financial Group',
    'CLX': 'Clorox',
    'CME': 'CME Group',
    'CMS': 'CMS Energy',
    'KO': 'Coca-Cola Company (The)',
    'CTSH': 'Cognizant',
    'COHR': 'Coherent Corp.',
    'COIN': 'Coinbase',
    'CL': 'Colgate-Palmolive',
    'CMCSA': 'Comcast',
    'FIX': 'Comfort Systems USA',
    'COP': 'ConocoPhillips',
    'ED': 'Consolidated Edison',
    'STZ': 'Constellation Brands',
    'CEG': 'Constellation Energy',
    'COO': 'Cooper Companies (The)',
    'CPRT': 'Copart',
    'GLW': 'Corning Inc.',
    'CPAY': 'Corpay',
    'CSGP': 'CoStar Group',
    'COST': 'Costco',
    'CRH': 'CRH plc',
    'CRWD': 'CrowdStrike',
    'CCI': 'Crown Castle',
    'CSX': 'CSX Corporation',
    'CMI': 'Cummins',
    'CVS': 'CVS Health',
    'DHR': 'Danaher Corporation',
    'DRI': 'Darden Restaurants',
    'DDOG': 'Datadog',
    'DVA': 'DaVita',
    'DECK': 'Deckers Brands',
    'DE': 'Deere & Company',
    'DELL': 'Dell Technologies',
    'DAL': 'Delta Air Lines',
    'DVN': 'Devon Energy',
    'DXCM': 'Dexcom',
    'FANG': 'Diamondback Energy',
    'DLR': 'Digital Realty',
    'DG': 'Dollar General',
    'DLTR': 'Dollar Tree',
    'D': 'Dominion Energy',
    'DPZ': "Domino's",
    'DASH': 'DoorDash',
    'DOV': 'Dover Corporation',
    'DOW': 'Dow Inc.',
    'DHI': 'D. R. Horton',
    'DTE': 'DTE Energy',
    'DUK': 'Duke Energy',
    'DD': 'DuPont',
    'ETN': 'Eaton Corporation',
    'EBAY': 'eBay Inc.',
    'ECHO': 'EchoStar',
    'ECL': 'Ecolab',
    'EIX': 'Edison International',
    'EW': 'Edwards Lifesciences',
    'ELV': 'Elevance Health',
    'EME': 'Emcor',
    'EMR': 'Emerson Electric',
    'ETR': 'Entergy',
    'EOG': 'EOG Resources',
    'EQT': 'EQT Corporation',
    'EFX': 'Equifax',
    'EQIX': 'Equinix',
    'ERIE': 'Erie Indemnity',
    'ESS': 'Essex Property Trust',
    'EL': 'Estée Lauder Companies (The)',
    'EG': 'Everest Group',
    'EVRG': 'Evergy',
    'P': 'Everpure',
    'ES': 'Eversource Energy',
    'EXC': 'Exelon',
    'EXE': 'Expand Energy',
    'EXPE': 'Expedia Group',
    'EXPD': 'Expeditors International',
    'EXR': 'Extra Space Storage',
    'XOM': 'ExxonMobil',
    'FFIV': 'F5, Inc.',
    'FDS': 'FactSet',
    'FICO': 'Fair Isaac',
    'FAST': 'Fastenal',
    'FRT': 'Federal Realty Investment Trust',
    'FDX': 'FedEx',
    'FDXF': 'FedEx Freight',
    'FERG': 'Ferguson Enterprises',
    'FIS': 'Fidelity National Information Services',
    'FITB': 'Fifth Third Bancorp',
    'FSLR': 'First Solar',
    'FE': 'FirstEnergy',
    'FISV': 'Fiserv',
    'FLEX': 'Flex Ltd.',
    'F': 'Ford Motor Company',
    'FTNT': 'Fortinet',
    'FTV': 'Fortive',
    'FOXA': 'Fox Corporation (Class A)',
    'BEN': 'Franklin Resources',
    'FCX': 'Freeport-McMoRan',
    'GRMN': 'Garmin',
    'IT': 'Gartner',
    'GE': 'GE Aerospace',
    'GEHC': 'GE HealthCare',
    'GEV': 'GE Vernova',
    'GEN': 'Gen Digital',
    'GNRC': 'Generac',
    'GD': 'General Dynamics',
    'GIS': 'General Mills',
    'GM': 'General Motors',
    'GPC': 'Genuine Parts Company',
    'GILD': 'Gilead Sciences',
    'GPN': 'Global Payments',
    'GL': 'Globe Life',
    'GDDY': 'GoDaddy',
    'GS': 'Goldman Sachs',
    'HAL': 'Halliburton',
    'HIG': 'Hartford (The)',
    'HAS': 'Hasbro',
    'HCA': 'HCA Healthcare',
    'DOC': 'Healthpeak Properties',
    'HSIC': 'Henry Schein',
    'HSY': 'Hershey Company (The)',
    'HPE': 'Hewlett Packard Enterprise',
    'HLT': 'Hilton Worldwide',
    'HD': 'Home Depot (The)',
    'HONA': 'Honeywell Aerospace',
    'HON': 'Honeywell Technologies',
    'HRL': 'Hormel Foods',
    'HST': 'Host Hotels & Resorts',
    'HWM': 'Howmet Aerospace',
    'HPQ': 'HP Inc.',
    'HUBB': 'Hubbell Incorporated',
    'HUM': 'Humana',
    'HBAN': 'Huntington Bancshares',
    'HII': 'Huntington Ingalls Industries',
    'IBM': 'IBM',
    'IEX': 'IDEX Corporation',
    'IDXX': 'Idexx Laboratories',
    'ITW': 'Illinois Tool Works',
    'ILMN': 'Illumina, Inc.',
    'INCY': 'Incyte',
    'IR': 'Ingersoll Rand',
    'PODD': 'Insulet Corporation',
    'INTC': 'Intel',
    'IBKR': 'Interactive Brokers',
    'ICE': 'Intercontinental Exchange',
    'IFF': 'International Flavors & Fragrances',
    'IP': 'International Paper',
    'INTU': 'Intuit',
    'ISRG': 'Intuitive Surgical',
    'IVZ': 'Invesco',
    'INVH': 'Invitation Homes',
    'IQV': 'IQVIA',
    'IRM': 'Iron Mountain',
    'JBHT': 'J.B. Hunt',
    'JBL': 'Jabil',
    'JKHY': 'Jack Henry & Associates',
    'J': 'Jacobs Solutions',
    'JNJ': 'Johnson & Johnson',
    'JCI': 'Johnson Controls',
    'JPM': 'JPMorgan Chase',
    'KDP': 'Keurig Dr Pepper',
    'KEY': 'KeyCorp',
    'KEYS': 'Keysight Technologies',
    'KMB': 'Kimberly-Clark',
    'KIM': 'Kimco Realty',
    'KMI': 'Kinder Morgan',
    'KKR': 'KKR & Co.',
    'KLAC': 'KLA Corporation',
    'KHC': 'Kraft Heinz',
    'KR': 'Kroger',
    'LHX': 'L3Harris',
    'LH': 'Labcorp',
    'LRCX': 'Lam Research',
    'LVS': 'Las Vegas Sands',
    'LDOS': 'Leidos',
    'LEN': 'Lennar',
    'LII': 'Lennox International',
    'LLY': 'Lilly (Eli)',
    'LIN': 'Linde plc',
    'LYV': 'Live Nation Entertainment',
    'LMT': 'Lockheed Martin',
    'L': 'Loews Corporation',
    'LOW': "Lowe's",
    'LULU': 'Lululemon Athletica',
    'LITE': 'Lumentum',
    'LYB': 'LyondellBasell',
    'MTB': 'M&T Bank',
    'MPC': 'Marathon Petroleum',
    'MAR': 'Marriott International',
    'MRSH': 'Marsh McLennan',
    'MLM': 'Martin Marietta Materials',
    'MRVL': 'Marvell Technology',
    'MAS': 'Masco',
    'MA': 'Mastercard',
    'MKC': 'McCormick & Company',
    'MCD': "McDonald's",
    'MCK': 'McKesson',
    'MDT': 'Medtronic',
    'MRK': 'Merck & Co.',
    'META': 'Meta Platforms',
    'MET': 'MetLife',
    'MTD': 'Mettler Toledo',
    'MGM': 'MGM Resorts',
    'MCHP': 'Microchip Technology',
    'MU': 'Micron Technology',
    'MSFT': 'Microsoft',
    'MAA': 'Mid-America Apartment Communities',
    'MRNA': 'Moderna',
    'MDLZ': 'Mondelez International',
    'MPWR': 'Monolithic Power Systems',
    'MNST': 'Monster Beverage',
    'MCO': "Moody's Corporation",
    'MS': 'Morgan Stanley',
    'MOS': 'Mosaic Company (The)',
    'MSI': 'Motorola Solutions',
    'MSCI': 'MSCI',
    'NDAQ': 'Nasdaq, Inc.',
    'NTAP': 'NetApp',
    'NFLX': 'Netflix',
    'NEM': 'Newmont',
    'NWSA': 'News Corp (Class A)',
    'NEE': 'NextEra Energy',
    'NKE': 'Nike, Inc.',
    'NI': 'NiSource',
    'NDSN': 'Nordson Corporation',
    'NSC': 'Norfolk Southern',
    'NTRS': 'Northern Trust',
    'NOC': 'Northrop Grumman',
    'NCLH': 'Norwegian Cruise Line Holdings',
    'NRG': 'NRG Energy',
    'NUE': 'Nucor',
    'NVDA': 'Nvidia',
    'NVR': 'NVR, Inc.',
    'NXPI': 'NXP Semiconductors',
    'ORLY': "O'Reilly Automotive",
    'OXY': 'Occidental Petroleum',
    'OKTA': 'Okta, Inc.',
    'ODFL': 'Old Dominion',
    'OMC': 'Omnicom Group',
    'ON': 'ON Semiconductor',
    'OKE': 'Oneok',
    'ORCL': 'Oracle Corporation',
    'OTIS': 'Otis Worldwide',
    'PCAR': 'Paccar',
    'PKG': 'Packaging Corporation of America',
    'PLTR': 'Palantir Technologies',
    'PANW': 'Palo Alto Networks',
    'PH': 'Parker Hannifin',
    'PAYX': 'Paychex',
    'PYPL': 'PayPal',
    'PNR': 'Pentair',
    'PEP': 'PepsiCo',
    'PFE': 'Pfizer',
    'PCG': 'PG&E Corporation',
    'PM': 'Philip Morris International',
    'PSX': 'Phillips 66',
    'PNW': 'Pinnacle West Capital',
    'PNC': 'PNC Financial Services',
    'PPG': 'PPG Industries',
    'PPL': 'PPL Corporation',
    'PFG': 'Principal Financial Group',
    'PG': 'Procter & Gamble',
    'PGR': 'Progressive Corporation',
    'PLD': 'Prologis',
    'PRU': 'Prudential Financial',
    'PTC': 'PTC Inc.',
    'PEG': 'Public Service Enterprise Group',
    'PSA': 'Public Storage',
    'PHM': 'PulteGroup',
    'Q': 'Qnity Electronics',
    'QCOM': 'Qualcomm',
    'PWR': 'Quanta Services',
    'DGX': 'Quest Diagnostics',
    'RL': 'Ralph Lauren Corporation',
    'RJF': 'Raymond James Financial',
    'RDDT': 'Reddit',
    'O': 'Realty Income',
    'REG': 'Regency Centers',
    'REGN': 'Regeneron Pharmaceuticals',
    'RF': 'Regions Financial Corporation',
    'RSG': 'Republic Services',
    'RMD': 'ResMed',
    'RVTY': 'Revvity',
    'HOOD': 'Robinhood Markets',
    'RKT': 'Rocket Companies',
    'ROK': 'Rockwell Automation',
    'ROL': 'Rollins, Inc.',
    'ROP': 'Roper Technologies',
    'ROST': 'Ross Stores',
    'RCL': 'Royal Caribbean Group',
    'RTX': 'RTX Corporation',
    'SPGI': 'S&P Global',
    'CRM': 'Salesforce',
    'SNDK': 'Sandisk',
    'SBAC': 'SBA Communications',
    'SLB': 'Schlumberger',
    'STX': 'Seagate Technology',
    'SRE': 'Sempra',
    'NOW': 'ServiceNow',
    'SN': 'SharkNinja',
    'SHW': 'Sherwin-Williams',
    'SPG': 'Simon Property Group',
    'SKYD': 'Skydance',
    'SWKS': 'Skyworks Solutions',
    'SJM': 'J.M. Smucker Company (The)',
    'SW': 'Smurfit Westrock',
    'SNA': 'Snap-on',
    'SOLV': 'Solventum',
    'SO': 'Southern Company',
    'LUV': 'Southwest Airlines',
    'SWK': 'Stanley Black & Decker',
    'SBUX': 'Starbucks',
    'STT': 'State Street Corporation',
    'STLD': 'Steel Dynamics',
    'STE': 'Steris',
    'SYK': 'Stryker Corporation',
    'SMCI': 'Supermicro',
    'SYF': 'Synchrony Financial',
    'SNPS': 'Synopsys',
    'SYY': 'Sysco',
    'TMUS': 'T-Mobile US',
    'TROW': 'T. Rowe Price',
    'TTWO': 'Take-Two Interactive',
    'TPR': 'Tapestry, Inc.',
    'TRGP': 'Targa Resources',
    'TGT': 'Target Corporation',
    'TEL': 'TE Connectivity',
    'TDY': 'Teledyne Technologies',
    'TER': 'Teradyne',
    'TSLA': 'Tesla, Inc.',
    'TXN': 'Texas Instruments',
    'TPL': 'Texas Pacific Land Corporation',
    'TXT': 'Textron',
    'TMO': 'Thermo Fisher Scientific',
    'TJX': 'TJX Companies',
    'TKO': 'TKO Group Holdings',
    'TSCO': 'Tractor Supply',
    'TT': 'Trane Technologies',
    'TDG': 'TransDigm Group',
    'TRV': 'Travelers Companies (The)',
    'TRMB': 'Trimble Inc.',
    'TFC': 'Truist Financial',
    'TWLO': 'Twilio',
    'TYL': 'Tyler Technologies',
    'TSN': 'Tyson Foods',
    'USB': 'U.S. Bancorp',
    'UBER': 'Uber',
    'UDR': 'UDR, Inc.',
    'ULTA': 'Ulta Beauty',
    'UNP': 'Union Pacific Corporation',
    'UAL': 'United Airlines Holdings',
    'UPS': 'United Parcel Service',
    'URI': 'United Rentals',
    'UNH': 'UnitedHealth Group',
    'UHS': 'Universal Health Services',
    'VLO': 'Valero Energy',
    'VEEV': 'Veeva Systems',
    'VTR': 'Ventas',
    'VLTO': 'Veralto',
    'VRSN': 'Verisign',
    'VRSK': 'Verisk Analytics',
    'VZ': 'Verizon',
    'VRTX': 'Vertex Pharmaceuticals',
    'VRT': 'Vertiv',
    'VTRS': 'Viatris',
    'VICI': 'Vici Properties',
    'V': 'Visa Inc.',
    'VST': 'Vistra Corp.',
    'VMRK': 'Vivmark Residential',
    'VMC': 'Vulcan Materials Company',
    'VYLR': 'Vylor',
    'WRB': 'W. R. Berkley Corporation',
    'GWW': 'W. W. Grainger',
    'WAB': 'Wabtec',
    'WMT': 'Walmart',
    'DIS': 'Walt Disney Company (The)',
    'WM': 'Waste Management',
    'WAT': 'Waters Corporation',
    'WEC': 'WEC Energy Group',
    'WFC': 'Wells Fargo',
    'WELL': 'Welltower',
    'WST': 'West Pharmaceutical Services',
    'WDC': 'Western Digital',
    'WY': 'Weyerhaeuser',
    'WSM': 'Williams-Sonoma, Inc.',
    'WMB': 'Williams Companies',
    'WTW': 'Willis Towers Watson',
    'WDAY': 'Workday, Inc.',
    'WYNN': 'Wynn Resorts',
    'XEL': 'Xcel Energy',
    'XYL': 'Xylem Inc.',
    'YUM': 'Yum! Brands',
    'ZBRA': 'Zebra Technologies',
    'ZBH': 'Zimmer Biomet',
    'ZTS': 'Zoetis',
}
CAP_BASE511=dict(list(CAP_MAP516.items())[:50])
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
    return dict(sorted(merged.items(),key=lambda x:-x[1]))


@st.cache_data(ttl=21600,show_spinner=False,max_entries=3)
def all_caps516(usday):
    req=Request(CAP_URL511,headers={"User-Agent":"Mozilla/5.0","Accept":"text/html"})
    with urlopen(req,timeout=9) as f:
        return parse_caps511(f.read(2500000).decode("utf-8"))


@st.cache_data(ttl=21600,show_spinner=False,max_entries=3)
def cap_snapshot511(usday):
    path=SNAPSHOT_PATH.parent/"sp500_caps511.json"
    try:
        caps=dict(list(all_caps516(usday).items())[:50])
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


SAVED59["MKC"]=(47.18, 5.53, 26.028, 72.41, 3.18691, 14, '2027-11', 3.29584, 3.165)
PRICES511["MKC"]=[47.18, 72.41]
HISTORY516["MKC"]=[47.94, 48.46, 48.4, 46.4, 44.14, 44.67, 45.54, 45.4, 45.25, 45.94, 44.81, 45.58, 44.64, 44.8, 45.71, 46.35, 45.86, 47.55, 46.32, 48.71, 48.12, 47.97, 47.48, 46.06, 46.8, 47.29, 48.82, 47.88, 50.48, 50.06, 48.4, 47.88, 46.72, 46.94, 46.41, 46.96, 47.13, 44.73, 46.33, 45.83, 47.4, 47.87, 49.03, 49.85, 49.66, 48.14, 48.68, 48.06, 48.37, 49.14, 49.73, 48.74, 48.17, 48.12, 48.46, 48.71, 48.01, 46.91, 47.0, 47.18]
COVID_CLOSE511["MKC"]=-30.604156
SAVED59["BRO"]=(72.68, 3.16, 38.48, 81.47, 4.74833, 21, '2027-12', 4.82516, 7.269)
PRICES511["BRO"]=[72.68, 81.47]
HISTORY516["BRO"]=[60.82, 60.24, 60.6, 60.9, 61.77, 59.91, 60.93, 60.97, 61.72, 63.75, 62.88, 63.65, 64.05, 64.8, 67.98, 69.4, 69.22, 70.9, 70.53, 74.49, 72.97, 71.08, 67.55, 65.88, 67.84, 69.76, 71.88, 70.92, 73.89, 74.38, 72.12, 71.0, 71.89, 71.39, 70.55, 71.93, 73.51, 72.25, 72.9, 72.35, 73.07, 72.73, 76.01, 78.43, 78.38, 76.71, 73.75, 76.61, 75.61, 75.26, 75.65, 76.0, 74.8, 73.75, 73.1, 72.44, 72.43, 71.61, 71.37, 72.68]
COVID_CLOSE511["BRO"]=-34.735104
SAVED59["PEP"]=(139.37,8.12,16.343,171.48,8.55469,25,"2027-12",8.97539,1.89)
SAVED59["MCD"]=(282.6,12.77,-.486,341.75,13.62734,33,"2027-12",13.97766,5.27)
GFC_DROPS518={'AAPL': -60.866741, 'AEP': -50.760495, 'AMAT': -62.349676, 'AMD': -87.628866, 'AMGN': -31.287601, 'AMT': -56.538629, 'AMZN': -65.254909, 'APD': -60.718664, 'BAC': -94.027011, 'BRK-B': -53.861583, 'BRO': -43.338164, 'CAT': -74.003283, 'COP': -63.322195, 'COST': -48.513264, 'CSCO': -60.035214, 'CVX': -45.23232, 'D': -44.294754, 'DE': -73.777591, 'DIS': -56.047365, 'DLR': -56.797887, 'DUK': -42.836398, 'ECL': -42.925429, 'EQIX': -69.87828, 'FCX': -86.651836, 'GE': -84.150405, 'GOOGL': -65.294761, 'GS': -79.025492, 'HD': -46.745561, 'IBM': -44.815387, 'INTC': -56.826304, 'JNJ': -35.474941, 'JPM': -68.104313, 'KO': -42.266626, 'LIN': -51.9598, 'LLY': -53.082836, 'LOW': -53.938767, 'LRCX': -73.257266, 'LULU': -92.258621, 'MA': -62.756249, 'MCD': -22.880966, 'MKC': -31.403383, 'MRK': -65.459932, 'MS': -86.684035, 'MSFT': -59.120348, 'MU': -84.220354, 'NEE': -48.89746, 'NEM': -61.686232, 'NFLX': -55.92136, 'NKE': -44.955045, 'NVDA': -85.078402, 'ORCL': -41.113945, 'PEP': -42.428049, 'PG': -40.832997, 'PLD': -85.306122, 'RTX': -53.743842, 'SHW': -35.716422, 'SO': -33.777779, 'SPG': -75.534796, 'TJX': -50.216216, 'TMO': -53.907497, 'TMUS': -57.516857, 'TXN': -62.366766, 'UNH': -72.3682, 'UNP': -59.928488, 'VLO': -81.077441, 'VZ': -45.307878, 'WELL': -49.321688, 'WFC': -79.59799, 'WMT': -26.515753, 'XOM': -34.539717}

# 이 프로젝트는 실적이 버틴 기업이 여러 위기에서 비슷한 폭으로 하락한 뒤
# 고점을 되찾은 사례를 보고 시작했다. 과거 낙폭은 매수 판단을 위한 질문이다.
GFC_LATER518=set("ABBV ANET AVGO CEG CRWD GEV META MPC PANW PLTR PSX TSLA".split())
GFC_PART518={"V","PM"}  # The public series starts during the window.
GFC_BREAK518={"DELL"}  # The current listing does not span the full window.


def gfc_observation518(close):
    p=pd.to_numeric(close,errors="coerce").dropna().sort_index()
    if (len(p)!=356 or not isinstance(p.index,pd.DatetimeIndex) or p.index.has_duplicates
            or (p<=0).any() or not all(math.isfinite(x) for x in p)
            or str(p.index[0].date())!=GFC_START or str(p.index[-1].date())!="2009-03-09"):
        return None
    return round(100*float((p/p.cummax()-1).min()),6)


@st.cache_data(show_spinner=False,ttl=86400,max_entries=16)
def gfc_missing518(symbols):
    if not symbols:
        return {}
    try:
        hist=yf.download(tickers=list(symbols),start=GFC_START,end=GFC_END,auto_adjust=False,
                         interval="1d",progress=False,threads=2,timeout=7,multi_level_index=True)
        return {t:gfc_observation518(get_hist_series(hist,"Close",t)) for t in symbols}
    except Exception:
        return {}


def gfc_map518(symbols):
    missing=tuple(sorted(set(symbols)-GFC_LATER518-GFC_PART518-GFC_BREAK518-GFC_DROPS518.keys()))
    return {**GFC_DROPS518,**(gfc_missing518(missing) if missing else {})}


def gfc_cell518(symbol,old):
    if symbol in GFC_LATER518:
        return "미상장"
    if symbol in GFC_PART518:
        return "기간 중 상장"
    if symbol in GFC_BREAK518:
        return "이력 단절"
    return f"{abs(old):.1f}%" if old is not None else "자료 부족"


def crisis_summary518(t,drop,covid,gfc):
    cells=[]
    for name,old in (("팬데믹",covid),("금융위기",gfc)):
        if old is None:
            msg=gfc_cell518(t,None) if name=="금융위기" else ("미상장" if t in LATER511 else "자료 부족")
        elif drop is None:
            msg=f"당시 {abs(old):.1f}% · 현재 자료 부족"
        else:
            delta=abs(drop)-abs(old)
            comment=("거의 같은 폭" if abs(delta)<.05 else
                     f'{abs(delta):.1f}%p 더 {"큼" if delta>0 else "작음"}')
            msg=f"당시 {abs(old):.1f}% · 지금이 {comment}" if abs(delta)>=.05 else f"당시 {abs(old):.1f}% · {comment}"
        cells.append(f"**{name}**　{msg}")
    current=f"{abs(drop):.1f}%" if drop is not None else "자료 부족"
    st.markdown("**현재 낙폭**　"+current+"  \n"+"  \n".join(cells))


def special_eps518(t):
    if t=="MKC" and pd.Timestamp.now(tz="America/New_York").date().isoformat()<"2027-04-01":
        st.caption("맥코믹의 2026 회계연도 1분기에는 멕시코 법인 지분 재평가로 주당 3.22달러의 세후 이익이 발생했어요. 해당 분기가 포함된 최근 12개월 EPS로 계산한 PER·배당성향은 낮게, 이익 유지 점수는 높게 보일 수 있어요. [분기보고서](https://www.sec.gov/Archives/edgar/data/63754/000006375426000329/mkc-20260831.htm)")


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
    extras=[t for t in dict.fromkeys(["JPM","GOOGL","PEP","MCD","NKE","LULU","MKC","BRO",*SEED_CODES,"MS","DELL"]) if t not in names]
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
    st.html(f'<div class="f56"><div class="eyebrow">{kicker}　/　V5.24</div><div class="h">{title}</div><div class="sub">{desc}</div></div>')


# One comparison price per row. Keep the underlying high and the detailed ladder
# on the company page. Changing the level never changes the scoring model.
SORT512=("시가총액순","낙폭 큰 순","매력점수순")
LEVELS521=(30,35,40,45,50)


def level_price521(high,n):
    high=positive59(high)
    return high*(100-n)/100 if high else None


def table_rows512(rows,query,order,level=30,ascending=False):
    term=query.strip().casefold()
    def sort_key(r):
        value=r["drop"] if order==SORT512[1] else r["score"] if order==SORT512[2] else r["base"]
        if order==SORT512[2] and value is not None and not ascending:
            value=-value
        return (r["extra"],value is None,value or 0,r["base"])
    records=[]
    for position,r in enumerate(sorted(rows,key=sort_key),1):
        if r["extra"] and not term:
            continue
        if term and not match515(r["t"],term,r["name"]):
            continue
        drop=max(0.,-r["drop"]) if r["drop"] is not None else None
        status=r["status"]
        covid=(f'{abs(r["covid"]):.1f}%' if r["covid"] is not None else status)
        if status=="도달":
            covid+=" ✓"
        records.append({
            "순위":str(position) if not r["extra"] else "＋",
            "기업명":r["name"],"티커":r["t"],"현재가":r["price"],
            "비교가":level_price521(r.get("high"),level),
            "낙폭":drop,"매력점수":r["score"],"팬데믹":covid,
            "금융위기":gfc_cell518(r["t"],r.get("gfc")),
        })
    # Search can include companies outside the main 50. Keep their ＋ marker
    # but compare their scores with every matching company.
    if term and order==SORT512[2]:
        def by_score(r):
            v=number56(r["매력점수"])
            return (v is None,0 if v is None else (v if ascending else -v))
        records.sort(key=by_score)
    return records


size512=st.components.v2.component(
    "timing_size_512",
    html='<div style="width:100%;height:1px"></div>',
    js="""
    export default function({parentElement,setStateValue,data}) {
      const el=parentElement.querySelector('div');
      let narrow=data.narrow, band=data.band;
      const observer=new ResizeObserver(([entry])=>{
        const w=entry.contentRect.width;
        if (data.bands && w>0) {
          const next=data.bands.filter(x=>w>=x).pop()||0;
          if(next!==band) {band=next; setStateValue("band",band);}
        } else if(w>0 && (w<650)!==narrow){
          narrow=w<650;
          setStateValue('narrow',narrow);
        }
      });
      observer.observe(el);
      return ()=>observer.disconnect();
    }
    """
)


# Real header buttons and body rows have separate touch targets. The client
# returns a ticker, never a row number that might refer to a different sort.
stock_grid522=st.components.v2.component("stock_grid_522",
    html='<div class="viewport" tabindex="0"></div>',
    css="""
    :host {display:block;min-width:0}
    .viewport{--edge:rgba(130,145,162,.22);--base:var(--st-background-color,#fff);
      --head:var(--st-secondary-background-color,#edf1f5);
      border:1px solid var(--edge);border-radius:10px;max-height:430px;overflow:auto;
      font:inherit;font-size:14px;font-variant-numeric:tabular-nums;scrollbar-width:thin;
      -webkit-text-size-adjust:100%;scroll-padding-top:45px;isolation:isolate}
    table{width:100%;border-collapse:separate;border-spacing:0;table-layout:fixed;color:inherit}
    td,th{padding:0 8px;box-sizing:border-box;border-bottom:1px solid var(--edge);
      background:var(--base);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
      text-align:right;height:37px;line-height:1.35}
    tbody tr:last-child td{border-bottom:none}
    th{position:sticky;top:0;background:var(--head);z-index:2;font-size:13px;font-weight:600;height:41px;padding:0}
    th button,td button{border:0;cursor:pointer;display:block;width:100%;height:100%;font:inherit;
      text-align:inherit;background:none;color:inherit;padding:0;white-space:nowrap;overflow:hidden;
      text-overflow:ellipsis;touch-action:manipulation;box-sizing:border-box}
    th button,th span{padding:0 8px}
    .left{text-align:left}
    .pin{position:sticky;left:0;z-index:1;box-shadow:1px 0 var(--edge)}
    th.pin{z-index:3}
    th[aria-sort] button{color:var(--accent);box-shadow:inset 0 -2px var(--accent)}
    th button:hover,button:focus-visible{background:rgba(30,168,153,.1)}
    button:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
    .score{font-weight:650}
    .pos{display:inline-block;min-width:1.5em;opacity:.65;font-size:12px;margin-right:4px}
    tbody tr{cursor:pointer;touch-action:manipulation}
    tr.active td,tr:focus-within td{background:color-mix(in srgb,var(--base) 89%,#14ac9a)}
    @media(hover:hover){tbody tr:hover td{background:color-mix(in srgb,var(--base) 92%,#14ac9a)}}
    .spark svg{display:block;height:26px;width:100%}
    .bar{display:inline-block;width:calc(100% - 52px);height:5px;border-radius:6px;
      margin-right:6px;background:var(--edge);vertical-align:middle;overflow:hidden}
    .bar i{display:block;height:100%;background:#e36565}
    .dense td,.dense th button,.dense th span{padding-left:4px;padding-right:4px}
    .dense td{height:43px;font-size:13px}.dense th{height:44px}
    .dense .pos{font-size:11px;margin-right:2px;min-width:1.3em}
    .dense td.left button{white-space:normal;word-break:keep-all;overflow-wrap:anywhere;
      line-height:1.26;min-height:42px;padding:4px 0}
    """,js=r"""
    export default function({parentElement,data,setTriggerValue}){
      const box=parentElement.querySelector('.viewport');
      const make=(tag,cls='',txt='')=>{const e=document.createElement(tag);e.className=cls;e.textContent=txt;return e};
      const {cols,rows,score,name,order}=data;
      const dense=data.dense;
      box.classList.toggle('dense',dense);
      box.style.setProperty('--accent',data.accent);
      box.setAttribute('aria-label',data.title);
      const headID=JSON.stringify([order,data.asc,data.view,data.term]);
      const keep=box.dataset.order===headID, top=keep?box.scrollTop:0, left=box.scrollLeft;
      box.dataset.order=headID;
      if(!keep)box.extra=null;
      const table=make('table'),cg=make('colgroup'),head=make('thead'),h=make('tr'),body=make('tbody');
      table.setAttribute('aria-label',data.title);
      const sum=cols.reduce((a,c)=>a+c[2],0);
      if(data.dividend)table.style.minWidth=sum+'px';
      head.append(h);table.append(cg,head,body);
      function chart(td,points){
        if(!points?.length){td.textContent='—';return}
        const lo=Math.min(...points),hi=Math.max(...points);
        const path=points.map((p,i)=>(i*100/Math.max(1,points.length-1))+','+(hi===lo?13:23-20*(p-lo)/(hi-lo))).join(' ');
        const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),line=document.createElementNS(ns,'polyline');
        svg.setAttribute('viewBox','0 0 100 26');svg.setAttribute('preserveAspectRatio','none');
        line.setAttribute('points',path);line.setAttribute('stroke','#10b39e');line.setAttribute('stroke-width','1.6');
        line.setAttribute('vector-effect','non-scaling-stroke');line.setAttribute('fill','none');
        svg.append(line);td.append(svg);td.title='$'+points[0].toFixed(2)+' → $'+points[points.length-1].toFixed(2);
      }
      function render(){
        h.replaceChildren();cg.replaceChildren();body.replaceChildren();
        const active=box.extra?.key??data.activeSort, asc=box.extra?.asc??data.asc;
        for(const [k,label,w,fmt,tip] of cols){
          const col=make('col');col.style.width=(w/sum*100)+'%';cg.append(col);
          const th=make('th',k===name?'left pin':k==='티커'?'left':'');th.scope='col';
          const sort=fmt!=='line', b=make(sort?'button':'span');
          const mark=k===active?(asc?' ↑':' ↓'):k===score?' ↕':'';
          b.textContent=label+mark;
          if(k===active)th.setAttribute('aria-sort',asc?'ascending':'descending');
          th.title=tip||label;
          if(sort){
            b.type='button';b.dataset.sort=k;
            b.setAttribute('aria-label',label+(k===active&&!asc?' 오름차순':' 내림차순'));
            b.onclick=ev=>{
              ev.stopPropagation();
              const up=k===active?!asc:false;
              if(k===score){
                box.extra=null;
                setTriggerValue('direction',up?'asc':'desc');
                return;
              }
              box.extra={key:k,asc:up};render();box.scrollTop=0;
            };
          }
          th.append(b);h.append(th);
        }
        const list=rows.slice();
        if(box.extra){
          const val=r=>{const v=r[active];if(['팬데믹','금융위기','순위'].includes(active))
              return Number.isFinite(parseFloat(v))?parseFloat(v):null;return v};
          list.sort((a,b)=>{const u=val(a),v=val(b);
            if(u==null||v==null)return (u==null)-(v==null);
            return (asc?1:-1)*(typeof u==='number'?u-v:String(u).localeCompare(String(v),'ko'))});
        }
        for(const r of list){
          const tr=make('tr',r.t===data.selected?'active':'');tr.dataset.ticker=r.t;
          tr.onclick=()=>setTriggerValue('pick',r.t);
          for(const [k,label,w,fmt] of cols){
            const v=r[k], td=make('td');td.dataset.col=k;
            if(k===name){
              td.className='left pin';const btn=make('button');btn.type='button';
              if(data.merge)btn.append(make('span','pos',r['순위']));
              btn.append(document.createTextNode(v));btn.title=v+' · '+r.t;
              btn.setAttribute('aria-label',v+' '+r.t+' 상세');td.append(btn);
            } else if(v==null){td.textContent='—';if(k===score)td.className='score'}
            else if(fmt==='line'){td.className='spark';chart(td,v)}
            else if(k===score){td.className='score';td.style.color=r.ink;td.textContent=v+'점'}
            else if(fmt==='drop'){
              if(!dense){const bar=make('span','bar'), fill=make('i');fill.style.width=Math.min(100,v)+'%';bar.append(fill);td.append(bar)}
              td.append(document.createTextNode(v.toFixed(1)+'%'));
            } else if(fmt==='usd')td.textContent='$'+v.toFixed(2);
            else if(fmt==='pct')td.textContent=v.toFixed(2)+'%';
            else if(fmt==='gap')td.textContent=(v>0?'+':'')+v.toFixed(2)+'%p';
            else if(fmt==='years')td.textContent=v+'년';
            else if(fmt==='won')td.textContent='₩'+Math.round(v).toLocaleString('ko-KR');
            else {td.textContent=v;if(k==='티커')td.className='left'}
            tr.append(td);
          }
          body.append(tr);
        }
      }
      render();box.replaceChildren(table);box.scrollTop=top;box.scrollLeft=left;
    }""")


def show_grid522(records,columns,order,compact,merge,active_sort,view,term,dividend=False):
    # Score sorting uses the same state as the sort control above the table.
    # A direction change never sets a company or requests a detail scroll.
    state=st.session_state
    grid_key="div_grid522" if dividend else "timing_grid522"
    sort_key="divsort514" if dividend else "sort512"
    score_order="매력점수" if dividend else SORT512[2]
    score="점수" if dividend else "매력점수"
    selected="divticker514" if dividend else "chosen511"
    focus="divfocus514" if dividend else "focus511"
    allowed=set(records["티커"])
    def direction():
        way=state[grid_key].get("direction")
        if way in ("asc","desc"):
            state[sort_key]=score_order
            state[sort_key+"_asc"]=way=="asc"
    def pick():
        symbol=state[grid_key].get("pick")
        if symbol in allowed:
            state[selected]=symbol
            state[focus]=True
            if not dividend:
                state.open521=True
    asc=bool(state.get(sort_key+"_asc")) if order==score_order else active_sort=="순위"
    items=json.loads(records.to_json(orient="records",force_ascii=False))
    for item in items:
        item.update(t=item["티커"],ink=ink517(item[score]))
    stock_grid522(key=grid_key,on_direction_change=direction,on_pick_change=pick,data=dict(
        title="배당 분석" if dividend else "매수 타이밍",cols=columns,rows=items,score=score,
        name="기업" if dividend else "기업명",order=order,asc=asc,view=view,term=term,
        dense=compact,merge=merge,selected=state.get(selected),dividend=dividend,
        activeSort=active_sort,accent=ink517(80)))
    # Preserve the native export, column and fullscreen tools on demand.
    if state.get(grid_key+"_tools",False):
        names={k:label for k,label,*_ in columns}
        fields=list(dict.fromkeys(["순위",columns[0][0],"티커"]+[c[0] for c in columns]))
        st.caption("내보내기용 표 · 기업 상세는 위 목록에서 열 수 있어요.")
        st.dataframe(records[fields].rename(columns=names),hide_index=True,width="stretch",
                     height=235,placeholder="—")


def reset_order522(key):
    st.session_state[key+"_asc"]=False


def choice521(label,options,key,fmt=str,hide=False):
    # A second click on a selected button should keep the same comparison.
    saved=key+"_value"
    def remember():
        if st.session_state.get(key) is None:
            st.session_state[key]=st.session_state[saved]
        else:
            st.session_state[saved]=st.session_state[key]
            if key=="view521" and st.session_state[key]=="점수·추이":
                st.session_state.sort512=SORT512[2]
                reset_order522("sort512")
    val=st.session_state.setdefault(saved,options[0])
    return st.segmented_control(label,options,default=val,format_func=fmt,key=key,
                                on_change=remember,label_visibility="collapsed" if hide else "visible") or val


@st.fragment
def show_table512(rows):
    # Only update the list for level changes. No company or quote fetch here.
    bands=[320,390,500,650,745,810,910]
    prior=st.session_state.get("width521",910)
    size=size512(key="size512",data={"bands":bands,"band":prior},on_band_change=lambda:None)
    width=prior if size.band is None else size.band
    st.session_state.width521=width
    compact=width<650
    a,b=st.columns([1.12,1],vertical_alignment="bottom")
    with a:
        order=st.radio("정렬 기준",SORT512,index=0,horizontal=True,key="sort512",on_change=reset_order522,args=("sort512",))
    with b:
        term=st.text_input("종목 검색",placeholder="기업명, 브랜드, 티커",key="search512",icon=":material/search:")
    view=choice521("표 보기",("위기 비교","가격 비교","점수·추이"),"view521",hide=True) if compact else "전체"
    level=st.session_state.get("level521_value",30)
    if view in ("가격 비교","전체"):
        level=choice521("52주 고점에서 이만큼 하락하면 얼마일까요?",LEVELS521,"level521",lambda n:f"{n}%")
    entries=table_rows512(rows,term,order,level,st.session_state.get("sort512_asc",False))
    # Render the controls before requesting the full rerun so that Streamlit
    # retains the search, sort and comparison widgets when a company opens.
    if st.session_state.pop("open521",False):
        st.rerun(scope="app")
    if not entries:
        st.info("일치하는 기업이 없어요. 검색어를 지우면 전체 목록이 나옵니다.")
        return
    tickers=tuple(e["티커"] for e in entries)
    records=pd.DataFrame(entries)
    for name in ("현재가","비교가","낙폭","매력점수"):
        records[name]=pd.to_numeric(records[name],errors="coerce")
    if view=="가격 비교":
        cols=["기업명","현재가","비교가","낙폭"]
        if width>=390:
            cols+=["매력점수"]
        if width>=500:
            cols+=["주가 추이"]
    elif view=="위기 비교":
        cols=["기업명","낙폭","팬데믹","금융위기"]
    elif view=="점수·추이":
        cols=["기업명","낙폭","매력점수","주가 추이"]
    else:
        cols=(["순위"] if width>=910 else [])+["기업명"]
        if width>=810:
            cols+=["티커"]
        cols+=["현재가","비교가","낙폭","매력점수","주가 추이","팬데믹","금융위기"]
    note="종목을 누르면 아래에 기업 분석이 열려요."
    if "팬데믹" in cols:
        note+="　✓ 팬데믹 당시 낙폭에 도달했거나 더 내린 기업"
    if "주가 추이" in cols:
        lines=[read_line516(t) for t in tickers]
        records["주가 추이"]=[line[2] if line else None for line in lines]
        dates=sorted({line[1] for line in lines if line})
        if dates:
            through=dates[0] if len(dates)==1 else dates[0]+" ~ "+dates[-1]
            note+=f"　최근 60거래일 추이 · {through} 기준"
    if "매력점수" in cols:
        note+="　점수 제목으로 정렬 전환"
    st.caption(note)
    if "매력점수" in cols:
        legend516()
    small=width<745
    specs={
        "순위":("순위",48,"text","검색 전 순위 · ＋는 추가 관찰 기업"),
        "기업명":("기업명",116 if not compact else 97,"text","기업 상세 보기"),
        "티커":("티커",66,"text"),
        "현재가":("현재가",79 if small else 86,"usd"),
        "비교가":(f"−{level}% 가격",83 if small else 92,"usd",f"52주 장중 고점에서 {level}% 하락한 가격"),
        "낙폭":("낙폭" if small else "현재 낙폭",57 if small else 108,"drop","52주 고점 대비 하락률"),
        "매력점수":("점수" if width<910 else "매력점수",66 if small else 96,"score","높은 순 / 낮은 순 전환 · —는 평가 보류"),
        "주가 추이":("추이" if small else "주가 추이",83 if small else 105,"line"),
        "팬데믹":("팬데믹",74 if small else 88,"text","2020년 최대 낙폭 · ✓ 도달 또는 초과"),
        "금융위기":("금융위기",88 if small else 96,"text","2007~2009년 최대 낙폭")}
    active_sort=dict(zip(SORT512,("순위","낙폭","매력점수")))[order]
    show_grid522(records,[(k,*specs[k]) for k in cols],order,small,width<910,active_sort,view,term)
    st.caption("낙폭은 52주 장중 고점 기준이에요. 과거 위기는 기간 내 종가로 계산했어요." if "팬데믹" in cols else "낙폭은 52주 장중 고점 대비 현재 하락률이에요.")


def screen510():
    st.html('<style>.st-key-size512{height:0!important;margin:0!important} [data-testid="stMainBlockContainer"]:has(#list512) [data-testid="stVerticalBlock"]{gap:.65rem}</style><div id="list512" style="scroll-margin-top:65px"></div>'+FUND_STYLE)
    st.title("매수 타이밍")
    st.caption("S&P 500 시총 상위 50개사 · 52주 고점 대비 하락률")
    with st.expander("왜 과거의 낙폭과 비교할까요?"):
        st.markdown("""기초 체력이 튼튼한 기업이 위기 때마다 비슷한 폭으로 하락하고, 시간이 지나 이전 고점을 되찾는 모습을 보면서 이 표를 만들었어요.

**이번에도 사업이 건재할까?** 가격이 얼마나 내렸는지 본 다음, 이익과 현금흐름이 버티는지 살펴보세요. 회복에 걸리는 시간은 위기마다 다르고 고점을 되찾지 못할 수도 있어요.""")

    snap,notice,names,extras=universe510()
    symbols=list(names)+extras
    cache=board_cache510()
    update_board510(symbols)
    rows=rows510(names,extras)
    hist={**COVID_CLOSE511,**history_missing511(tuple(t for t in symbols if t not in COVID_CLOSE511 and t not in LATER511))}
    gfc=gfc_map518(symbols)
    for r in rows:
        r["gfc"]=gfc.get(r["t"])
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
        back513(data={"focus":focus},key="back513_"+active)
        inline511(active,r,snap,names,extras)
    with st.expander("표 읽는 법과 자료 출처"):
        st.toggle("목록 아래에 다운로드·전체 화면 도구 표시",key="timing_grid522_tools")
        if notice:
            st.caption(notice)
        st.markdown(f"""- **시총**은 [Slickcharts의 S&P 500 구성 종목]({CAP_URL511}) 시총을 기업 단위로 합산합니다. 알파벳의 두 종류 주식은 GOOGL로 묶습니다. 순위는 현재 정렬 기준이며 검색해도 유지됩니다.
- **현재 낙폭**은 최근 주가가 52주 장중 최고가에서 얼마나 하락했는지 보여줍니다. 하락 폭은 양수로 표시합니다.
- **하락 가격**은 52주 고점에서 선택한 비율만큼 내린 가격입니다. 고점이 100달러라면 30%를 선택했을 때 70달러입니다. 이 비율은 순위나 매력점수에 영향을 주지 않습니다.
- **팬데믹 낙폭**은 2020년 2월 19일~3월 23일 중 앞선 최고 종가에서 이후 종가까지 가장 많이 내린 비율입니다. 현재 낙폭과 기준 가격이 다릅니다. 도달 여부는 반올림 전 값으로 판단하며 바닥을 의미하지 않습니다.
- **금융위기**는 2007년 10월 9일~2009년 3월 9일 356거래일의 최대 낙폭입니다. 각 거래일 종가를 그날까지의 최고 종가로 나눈 값이 가장 작았던 날을 사용합니다. 주식분할 반영, 배당 제외 기준입니다.
- **미상장**은 위기 이후 상장, **기간 중 상장**은 비교 기간 전체를 채우지 못한 경우입니다. **이력 단절**은 연속 비교가 어려운 경우입니다. **자료 부족**은 검증할 수 없는 시세입니다. 기업 분할·합병에 따라 당시 사업과 지금의 사업은 다를 수 있어요.
- 위기의 기간이 다르고 현재 상위 기업 위주로 선정해 생존 편향이 있습니다. 두 위기의 낙폭은 매력점수에 더하지 않습니다.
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
        if st.button("진행 상황 확인"):
            st.rerun()
    elif seconds:
        st.caption(f"{note} 다음 전체 조회까지 약 {(seconds+59)//60}분")
        if st.button("저장한 목록 다시 읽기"):
            st.rerun()
    elif st.button("전체 시세 순차 갱신"):
        update_board510(symbols,force=True)
        st.rerun()


@st.cache_data(ttl=86400,show_spinner=False,max_entries=75)
def crisis510(symbol):
    cov=COVID_CLOSE511.get(symbol)
    if cov is None and symbol not in LATER511:
        cov=history_missing511((symbol,)).get(symbol)
    return [cov,gfc_map518([symbol]).get(symbol)]


def crisis_panel510(t,d):
    with st.expander("과거 위기 때의 낙폭과 하락률별 가격"):
        if d["high"]:
            st.caption(f'52주 장중 고점 {fmt_money(d["high"])} 기준 · 목표 매수가를 뜻하지 않습니다.')
            st.dataframe(pd.DataFrame([{"고점 대비":f"−{n}%","해당 가격":fmt_money(level_price521(d["high"],n))} for n in (10,15,20,25,30,35,40,45,50)]),hide_index=True,width="stretch")
        if st.button("과거 위기 낙폭 조회",key="crisis_"+t):
            with st.spinner("종가를 비교하고 있어요…"):
                vals=crisis510(t)
            for label,v in zip(("팬데믹 · 2020.02.19~03.23","금융위기 · 2007.10.09~2009.03.09"),vals):
                status=gfc_cell518(t,v) if label.startswith("금융위기") else ("미상장" if t in LATER511 else "자료 부족")
                st.write(label+"　"+(f"**{abs(v):.1f}%**" if v is not None else status))
            st.caption("해당 기간 종가 기준 최대 낙폭입니다. 현재 52주 장중 고점 대비 하락률과는 기준이 다릅니다.")
        links=build_external_links(t)
        st.markdown("　·　".join(f"[{k}]({v})" for k,v in links.items()))


def group514(df,group,sectors,order,search,ascending=False):
    streak=df["연속 배당성장 연수"]
    lo,hi={"50년 이상":(50,999),"25~49년":(25,49),"10~24년":(10,24),"25년 이상":(25,999),"전체":(10,999)}[group]
    mask=streak.between(lo,hi)
    if sectors:
        mask&=df["섹터"].isin(sectors)
    frame=df[mask].copy()
    frame["회사"]=[DIV_NAMES514.get(t,n) for t,n in zip(frame["티커"],frame["기업명"])]
    by={"평균 대비":"배당률 갭(%p)","배당률":"현재 배당률(%)","매력점수":"배당 매력 점수",
        "성장률":"5년 성장률","인상 연수":"연속 배당성장 연수"}[order]
    frame=frame.sort_values([by,"티커"],ascending=[ascending and order=="매력점수",True],na_position="last")
    frame["순위"]=range(1,len(frame)+1)
    if search.strip() and len(frame):
        exact=frame["티커"].eq(search.strip().upper())
        mask=exact if exact.any() else [match515(t,search,n) for t,n in zip(frame["티커"],frame["기업명"])]
        frame=frame.loc[mask]
    return frame


def table514(frame,compact,amount,order,query):
    names=frame["회사"]
    records=pd.DataFrame({"기업":names,"현재":frame["현재 배당률(%)"], "평균 대비":frame["배당률 갭(%p)"],
        "점수":frame["배당 매력 점수"],"5년 평균":frame["5년 평균 배당률(%)"],
        "티커":frame["티커"],"인상 연수":frame["연속 배당성장 연수"],
        "5년 성장률":frame["5년 성장률"],"현재가":frame["현재가"],"5년 최저":frame["5년 최저"],
        "5년 최고":frame["5년 최고"],"세전 연 배당":pd.to_numeric(frame["현재 배당률(%)"],errors="coerce")*amount*100})
    for col in records:
        if col not in ["기업","티커"]:
            records[col]=pd.to_numeric(records[col],errors="coerce")
    records["순위"]=frame["순위"]
    cols=[("기업","기업명",102 if compact else 142,"text"),
          ("현재","배당률" if compact else "현재 배당률",72 if compact else 115,"pct"),
          ("평균 대비","평균 대비",87 if compact else 110,"gap"),
          ("점수","점수" if compact else "매력점수",64 if compact else 106,"score"),
          ("5년 평균","5년 월말 평균",114,"pct"),("티커","티커",78,"text"),
          ("인상 연수","인상 연수",94,"years"),("5년 성장률","5년 성장률",103,"pct"),
          ("현재가","현재가",93,"usd"),("5년 최저","5년 월말 최저",112,"pct"),
          ("5년 최고","5년 월말 최고",112,"pct"),("세전 연 배당","세전 연 배당",122,"won")]
    if not compact:
        cols.insert(0,("순위","순위",53,"text"))
        cols.insert(2,cols.pop(6))
    legend516()
    active={"평균 대비":"평균 대비","배당률":"현재","매력점수":"점수","성장률":"5년 성장률","인상 연수":"인상 연수"}[order]
    show_grid522(records,cols,order,compact,compact,active,"dividend",query,True)


def dividend_board510():
    st.html('<style>.st-key-divsize514{height:0!important;margin:0!important} [data-testid="stMainBlockContainer"]:has(#list514) [data-testid="stVerticalBlock"]{gap:.65rem}</style><div id="list514" style="scroll-margin-top:65px"></div>'+FUND_STYLE)
    st.title("배당 분석")
    st.caption("평소보다 배당률이 높아진 기업을 찾아보세요.")
    size=size512(key="divsize514",data={"narrow":st.session_state.get("divsmall514",False)},on_narrow_change=lambda:None)
    compact=bool(size.narrow)
    st.session_state.divsmall514=compact
    g,a,b=st.columns([1,1,1.3])
    group=g.selectbox("연속 배당 인상",["25년 이상","50년 이상","25~49년","10~24년","전체"],key="divgroup514")
    order=a.selectbox("정렬 기준",["평균 대비","배당률","매력점수","성장률","인상 연수"],key="divsort514",on_change=reset_order522,args=("divsort514",))
    query=b.text_input("기업·브랜드 검색",placeholder="스팸, 펩시코, PEP",icon=":material/search:",key="divterm514")
    with st.expander("업종과 투자금 설정"):
        sectors=st.multiselect("업종",sorted({i["sector"] for i in ALL515}),format_func=lambda x:SECTOR514.get(x,x),key="divsec514")
        amount=st.number_input("가정 투자금 (만원)",min_value=1,max_value=10000000,value=st.session_state.get("budget510",1000),step=100,key="amount_enter510")
        st.session_state["budget510"]=amount
    if group=="10~24년":
        st.caption("추가로 고른 9개 기업 · 2025년까지 연간 주당 배당금이 연속으로 증가한 기간입니다.")
    data=dataset514(group)
    df=data[0]
    frame=group514(df,group,sectors,order,query,st.session_state.get("divsort514_asc",False))
    if len(frame):
        st.caption(f"{len(frame)}개 기업 · 눌러서 5년 차트 보기 · 좌우 스크롤")
        table514(frame,compact,amount,order,query)
    elif not brand_help515(query,group,sectors):
        st.info("조건에 맞는 기업이 없어요. 검색어나 업종을 바꿔 보세요.")
    dates=frame["기준일"].dropna()
    if len(dates):
        stamp=dates.min() if dates.min()==dates.max() else dates.min()+" ~ "+dates.max()
        st.caption(f"미국 시세 {stamp} · 평균 대비는 5년 평균과의 차이 · — 자료 부족")
    failed=tuple(frame.loc[frame["현재 배당률(%)"].isna(),"야후티커"])
    if failed:
        st.caption(f"표의 {len(frame)}개 중 {len(failed)}개는 배당률 미확인 · 재조회 간격 약 2분 30초")
        if st.button(f"누락된 {len(failed)}개만 다시 조회",key="partial514"):
            with st.spinner("누락된 기업만 확인하고 있어요…"):
                try:
                    sub=load_dividend_data([item for item in ALL515 if item["yf_ticker"] in failed],window=int(time.time()//150))
                    save_retry514(sub)
                except Exception:
                    st.warning("추가 자료를 받지 못했어요. 잠시 후 다시 시도하세요.")
                else:
                    st.rerun()
    active=st.session_state.get("divticker514")
    focus=st.session_state.pop("divfocus514",False)
    if active and active not in set(frame["티커"]):
        st.session_state.pop("divticker514",None)
    elif active:
        st.divider()
        back513(data={"focus":focus,"id":"list514"},key="return514_"+active)
        dividend_detail510(active,data)
    with st.expander("목록과 점수 읽는 법"):
        st.toggle("목록 아래에 다운로드·전체 화면 도구 표시",key="div_grid522_tools")
        st.markdown(SCORING514)
        st.caption("기본 목록은 기존 25년 이상 68개사입니다. 인상 연수는 2026년 12월에 일부 갱신한 고정값이며 분사·특별배당 처리에 따라 다를 수 있어요. 10~24년 그룹은 기술·금융·소비재 등에서 고른 9개사로, 2025년까지 배당락일 기준 연간 주당 배당금 합계가 매년 증가한 기간을 사용해요. 전체는 두 그룹을 합친 77개사예요.")
        st.markdown("[인상 연수 참고 자료](https://stockanalysis.com/list/dividend-aristocrats/) · [펩시코](https://www.pepsico.com/investors/dividend-information) · [맥도날드](https://mcdonalds.mediaroom.com/2026-09-17-McDONALDS-MARKS-50-CONSECUTIVE-YEARS-OF-DIVIDEND-INCREASES%2C-JOINING-THE-RANKS-OF-DIVIDEND-KINGS)")
        st.caption(f"세전 연 배당은 {amount:,}만원에 현재 배당률을 곱한 값입니다. 시세와 배당은 Yahoo Finance에서 조회하고 최대 1시간 보관합니다.")
        st.button("전체 배당 자료 새로 조회",on_click=clear514)



def fundamentals56():
    snapshot,notice,names,extras=universe510()
    via=st.query_params.get("via","timing")
    wanted=st.query_params.get("ticker","")
    choices=list(dict.fromkeys([*names,*extras,*GROUP524]))
    if via in ("ranking","insiders"):
        st.page_link(INSIDE_PAGE,label="← 내부자 매수",query_params={"ticker":wanted} if via=="insiders" else {})
    elif via=="div" and wanted in {i["ticker"] for i in ALL515}:
        if st.button("배당 상세로 돌아가기"):
            st.switch_page(DIV_DETAIL,query_params={"ticker":wanted})
    else:
        st.page_link(TIMING_PAGE,label="매수 타이밍 목록")
    if wanted and wanted not in choices:
        st.info("현재 분석 대상에 없는 종목입니다. 목록에서 다시 선택해주세요.")
        return
    if notice:
        st.caption(notice)
    main=wanted or ("AAPL" if "AAPL" in choices else choices[0])
    heading510("FUNDAMENTALS",escape(names.get(main,KOREAN_NAMES.get(main,main)))+" · "+escape(main),"기업 분석 · 최근 실적과 전망을 살펴보세요.")
    other=st.selectbox("다른 기업 검색",choices,index=None,placeholder="다른 기업 검색",format_func=lambda t:f"{names.get(t,KOREAN_NAMES.get(t,t))}  ·  {t}",label_visibility="collapsed",key="jump510_"+main)
    if other and other!=main:
        st.switch_page(COMPANY_PAGE,query_params={"ticker":other,"via":"timing"})
    render_full511(main,snapshot)


def inline511(main,row,snapshot,names,extras):
    st.subheader(f'{row["name"]} ({main}) 상세')
    drop=row["drop"]
    crisis_summary518(main,drop,row["covid"],row.get("gfc"))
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
    profile515(main)
    special_eps518(main)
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
        st.caption(f'시총 자료 기준일 {snapshot["day"]} · 조회 시세는 약 30분, 연간 재무제표는 1시간, SEC 공시는 하루 동안 보관합니다. 시세 조회가 불완전하면 3분 뒤 다시 조회할 수 있습니다. 정상 조회한 시세와 추정치는 서버에 종목별로 임시 보관하며 미국 기준 7일 이내 값만 사용합니다. 비자와 버크셔 해서웨이는 종류별 공시를 확인해 저장한 값입니다.')
        st.markdown(f"[{main} 재무제표 · Yahoo Finance](https://finance.yahoo.com/quote/{main}/financials/)")
    if st.button("기업 자료 다시 조회"):
        company56.clear(main)
        st.session_state["focus516" if st.session_state.get("sector516") else "focus511"]=True
        load_eps57.clear(main)
        quote59.clear(main)
        good_quote59.clear(main)
        st.rerun()


# GICS groups are a dated constituent map. Only the market caps determine rank.
SECTOR_UI516={
 "Consumer Staples":("필수소비재","식료품, 음료, 생활용품처럼 일상에서 반복해서 구매하는 제품을 다뤄요."),
 "Energy":("에너지","원유와 천연가스를 찾고 생산하거나 휘발유와 같은 연료로 가공해요."),
 "Information Technology":("정보기술","반도체와 컴퓨터, 소프트웨어와 IT 서비스를 공급해요."),
 "Financials":("금융","은행, 보험, 투자회사와 카드 결제망을 운영하는 기업이 포함돼요."),
 "Health Care":("헬스케어","의약품과 의료기기를 개발하고 건강보험과 진료 서비스를 제공해요."),
 "Consumer Discretionary":("경기소비재","자동차와 외식처럼 소비 여력에 따라 지출이 달라지는 제품과 서비스를 다뤄요."),
 "Industrials":("산업재","공장과 건설 현장의 장비, 항공기와 물류 서비스를 공급해요."),
 "Communication Services":("커뮤니케이션","통신망을 운영하고 검색과 소셜미디어, 영상 콘텐츠를 제공해요."),
 "Materials":("소재","금속과 화학제품, 산업용 가스 등 다른 제품의 재료를 만들어요."),
 "Utilities":("유틸리티","가정과 기업에 전기, 가스, 수도 같은 필수 서비스를 공급해요."),
 "Real Estate":("부동산","물류센터, 병원, 데이터센터 같은 부동산을 보유하거나 운영해요.")}
PROFILES515.update({
 "VZ":("미국에서 개인과 기업에 통신 서비스를 제공해요.","버라이즌 이동통신 · 파이오스 광인터넷"),
 "TMUS":("미국에서 휴대전화와 가정용 인터넷 서비스를 운영해요.","T-모바일 · 메트로 바이 T-모바일"),
 "TJX":("의류와 가정용품을 여러 브랜드에서 매입해 할인 판매해요.","TJ맥스 · 마셜스 · 홈굿즈"),
 "COP":("원유와 천연가스 매장지를 찾아 자원을 생산해요.","미국 셰일오일 · 천연가스"),
 "VLO":("원유를 정제하고 재생 연료도 생산해요.","휘발유 · 경유 · 에탄올"),
 "MPC":("정유 공장과 연료 운송·저장 시설을 운영해요.","마라톤 브랜드 연료 · 정제유"),
 "PSX":("원유를 정제하고 석유제품을 운송·판매해요.","필립스 66 · 코노코 · 76 주유소"),
 "GEV":("발전소와 전력망에 필요한 장비를 만들어요.","가스터빈 · 풍력터빈 · 송전 장비"),
 "DE":("농사와 건설 현장에 쓰이는 대형 기계를 만들어요.","존디어 트랙터 · 콤바인"),
 "UNP":("미국 서부를 중심으로 철도를 이용해 화물을 운송해요.","곡물 · 자동차 · 컨테이너 운송"),
 "NEM":("광산을 개발하고 금과 구리 등을 생산해요.","금 · 구리"),
 "FCX":("광산에서 구리와 금 등을 채굴하고 가공해요.","전기 배선용 구리 · 금 · 몰리브덴"),
 "WELL":("노인 주거시설과 의료 관련 부동산에 투자해요.","시니어 주거시설 · 외래 진료시설"),
 "PLD":("기업이 제품을 보관하고 배송하는 건물을 임대해요.","물류센터 · 유통 창고"),
 "EQIX":("기업이 서버를 설치하고 서로 전산망을 연결하는 공간을 제공해요.","데이터센터 임대 · 네트워크 연결"),
 "AMT":("이동통신사가 안테나를 설치할 공간을 임대해요.","통신탑 · 무선통신 설비 부지"),
 "SPG":("대형 쇼핑센터와 아울렛을 보유하고 매장을 임대해요.","사이먼 쇼핑몰 · 프리미엄 아울렛"),
 "DLR":("서버 운용에 필요한 전력과 냉각 시설을 갖춘 건물을 임대해요.","데이터센터 · 서버 설치 공간"),
 "SO":("미국 남동부를 중심으로 전기와 가스를 공급해요.","조지아 파워 · 앨라배마 파워"),
 "DUK":("미국 여러 주에서 발전소와 전력망을 운영해요.","가정용 전기 · 도시가스"),
 "CEG":("원자력 발전소 등을 운영해 기업과 가정에 에너지를 판매해요.","원자력 발전 · 전력 공급 계약"),
 "AEP":("미국에서 전기를 생산하고 장거리 송전망을 운영해요.","송전선 · 지역 전력 공급"),
 "D":("미국 버지니아주 등에서 가정과 기업에 전력을 공급해요.","전기 공급 · 발전소 운영")})
NAMES516={**DIV_NAMES514,"TJX":"TJX 컴퍼니스","COP":"코노코필립스","VLO":"발레로 에너지",
 "MPC":"마라톤 페트롤리엄","PSX":"필립스 66","DE":"디어 앤 컴퍼니","UNP":"유니언 퍼시픽",
 "NEM":"뉴몬트","FCX":"프리포트 맥모란","PLD":"프롤로지스","AMT":"아메리칸 타워",
 "SPG":"사이먼 프로퍼티","DLR":"디지털 리얼티","SO":"서던 컴퍼니","DUK":"듀크 에너지",
 "AEP":"아메리칸 일렉트릭 파워","D":"도미니언 에너지"}


def sector_caps516():
    day=pd.Timestamp.now(tz="America/New_York").date().isoformat()
    try:
        caps=all_caps516(day)
        if set(caps)==set(CAP_MAP516):
            return caps,day,False
    except Exception:
        pass
    return CAP_MAP516,"2026-12-19",True


def cap_text516(v):
    return f"${v/1e12:,.2f}조" if v>=1e12 else f"${v/1e8:,.0f}억"


cards516=st.components.v2.component("sectors516",html='<div class="sectors"></div>',
    css="""
      :host{display:block}.sectors{container-type:inline-size}
      .cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px}
      button{background:transparent;border-radius:14px;color:inherit;text-align:left;cursor:pointer;
        border:1px solid #8999a749;padding:16px;min-width:0;display:grid;gap:10px;font:inherit}
      button:hover,button[aria-pressed=true]{background:#10b4a40f;border-color:#12b29f}
      button:focus-visible{outline:2px solid #12b29f;outline-offset:2px}
      .line,.total,.name{display:flex;gap:8px;align-items:center}
      .line,.total{justify-content:space-between;font-size:13px}
      .name{font-size:18px;font-weight:700;line-height:1.35;word-break:keep-all}
      .rank{border-radius:6px;background:#8999a721;padding:3px 7px;font-weight:600}
      .symbol{font-weight:650;letter-spacing:.05em}.arrow{font-size:22px;line-height:18px;color:#13b5a5}
      small{font-size:13px;opacity:.79;white-space:nowrap;text-overflow:ellipsis;overflow:hidden}
      .total{padding-top:9px;border-top:1px solid #8999a736;font-variant-numeric:tabular-nums}
      @container(max-width:810px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
      @container(max-width:520px){
        .cards{grid-template-columns:1fr;gap:7px}
        button{padding:11px 12px;grid-template-columns:minmax(0,1fr) auto;gap:5px 4px;align-items:center}
        .name{font-size:15px;grid-row:1;grid-column:1;gap:6px}
        small{font-size:12px;grid-row:2;grid-column:1}
        .line{grid-column:2;grid-row:1;justify-content:flex-end;font-size:12px}
        .total{grid-column:2;grid-row:2;font-size:12px;border:0;padding:0;justify-content:flex-end}
        .total span{display:none}.rank{font-size:12px;padding:2px 6px}}
    """, js="""export default function({parentElement,data,setTriggerValue}){
      const root=parentElement.querySelector('.sectors');
      const grid=document.createElement('div');grid.className='cards';
      for(const r of data.rows){
        const b=document.createElement('button');b.type='button';b.dataset.symbol=r.t;
        b.setAttribute('aria-pressed',String(r.t===data.active));b.setAttribute('aria-label',r.name+' '+r.t+' 기업 분석');
        b.innerHTML='<div class="line"><span class="symbol"></span><span class="arrow">›</span></div><div class="name"><span class="rank"></span><span class="title"></span></div><small></small><div class="total"><span>시가총액</span><b></b></div>';
        for(const [sel,val] of [['.symbol',r.t],['.rank',r.rank],['.title',r.name],['small',r.items],['b',r.cap]])b.querySelector(sel).textContent=val;
        b.onclick=()=>setTriggerValue('pick',r.t);grid.appendChild(b);
      }
      root.replaceChildren(grid);
    }""")


def sectors516():
    st.html('<div id="sectors516" style="scroll-margin-top:75px"></div>'+FUND_STYLE)
    st.title("업종별 탐색")
    st.caption("S&P 500 · 업종별 시가총액 상위 6개사 · 기업을 누르면 아래에 분석이 열려요.")
    sector=st.pills("업종",list(SECTOR_UI516),default="Consumer Staples",key="sector516",
        format_func=lambda x:SECTOR_UI516[x][0],label_visibility="collapsed")
    if not sector:
        st.info("살펴볼 업종을 선택하세요.")
        return
    label,desc=SECTOR_UI516[sector]
    caps,day,saved=sector_caps516()
    tickers=sorted(SECTOR_GROUPS516[sector],key=caps.get,reverse=True)[:6]
    names={t:NAMES516.get(t,EN516.get(t,t)) for t in tickers}
    st.subheader(label)
    st.caption(desc)
    rows=[dict(rank=i,t=t,name=names[t],items=PROFILES515[t][1] if t in PROFILES515 else EN516.get(t,t),
               cap=cap_text516(caps[t])) for i,t in enumerate(tickers,1)]
    active=st.session_state.get("active516",{}).get(sector)
    if active not in names:
        active=None
    picked=cards516(data={"rows":rows,"active":active},key="cards516_"+sector.replace(" ","_"),
                    on_pick_change=lambda:None).pick
    if picked in names:
        st.session_state.setdefault("active516",{})[sector]=picked
        st.session_state.focus516=True
        st.rerun()
    st.caption(f'시가총액 · 미국 달러 · {"저장 자료" if saved else "조회일"} {day} · 업종 분류 2026-12-19 기준')
    if active:
        st.divider()
        focus=st.session_state.pop("focus516",False)
        back513(data={"focus":focus,"id":"sectors516"},key="return516_"+active)
        st.subheader(f"{names[active]} ({active})")
        render_full511(active,{"day":day,"caps":caps,"saved":saved})
    with st.expander("기업 선정 기준과 출처"):
        st.markdown("시가총액을 기업 단위로 합산해 정렬했어요. 알파벳은 두 종류 주식을 합쳐 GOOGL로 표시해요. 업종 분류와 현재 구성 종목이 맞지 않거나 조회가 지연되면 저장된 순위를 표시해요.")
        st.markdown("[시가총액 · Slickcharts](https://www.slickcharts.com/sp500) · [업종 분류 · S&P 500 구성표](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies)")


# Fiscal-year-end ratios and dated FCF yields from Stock Analysis.
RATIOS523={
    "AAPL":[2026,[37.66,33.85,36.95,27.6,24.22],2.77],
    "GOOGL":[2025,[28.61,23.21,23.79,19.09,25.28],0.57],
    "NVDA":[2026,[37.98,47.93,50.65,114.74,58.55],4.38],
    "MSFT":[2026,[20.72,36.31,37.69,34.99,26.41],1.79],
    "AMZN":[2025,[31.77,38.94,51.61,None,50.68],-1.64],
    "AVGO":[2026,[34.24,75.48,133.83,24.57,17.07],2.42],
    "META":[2025,[27.52,23.7,23.28,13.6,23.77],1.57],
    "TSLA":[2025,[394.22,181.82,52.66,30.91,192.54],0.21],
    "LLY":[2025,[46.62,65.64,100.04,55.66,44.86],1.68],
    "WMT":[2026,[43.37,40.57,28.68,33.22,28.36],1.34],
    "MU":[2026,[12.74,15.99,136.21,None,7.28],9.98],
    "AMD":[2025,[80.74,123.8,278.85,79.11,55.81],0.83],
    "JPM":[2025,[15.75,11.87,10.3,10.96,10.06],None],
    "V":[2026,[28.76,33.04,27.76,27.39,24.93],2.73],
    "XOM":[2025,[17.59,14.04,11.1,8.15,11.24],6.83],
    "JNJ":[2025,[18.66,24.83,10.73,25.74,21.57],3.37],
    "MA":[2025,[34.25,37.54,35.73,33.67,40.64],2.82],
    "CSCO":[2026,[33.92,26.72,18.69,16.83,15.91],2.66],
    "ABBV":[2025,[96.47,74.1,56.77,24.25,20.87],3.74],
    "PLTR":[2025,[260.71,372.76,178.06,None,None],0.82],
    "COST":[2026,[45.45,51.65,53.7,38.33,40.31],2.05],
    "PG":[2026,[21.68,23.82,26.67,24.89,23.86],3.8],
    "KO":[2025,[22.94,25.23,23.78,28.83,26.18],3.55],
    "PANW":[2026,[880.92,102.25,40.79,173.87,None],1.07],
    "CVX":[2025,[24.78,14.74,13.14,9.72,14.37],8.71],
    "ORCL":[2026,[38.23,37.31,30.77,33.64,28.57],-11.42],
    "GE":[2025,[37.33,27.53,15.12,1795.19,None],2.29],
    "MRK":[2025,[14.31,14.7,756.88,19.38,14.84],4.4],
    "HD":[2026,[26.34,27.64,23.35,18.87,23.29],4.56],
    "BAC":[2025,[13.82,13.31,10.81,10.21,11.92],None],
    "INTC":[2025,[None,None,125.43,13.61,10.5],1.21],
    "UNH":[2025,[24.8,32.32,21.76,24.62,27.36],7.34],
    "ANET":[2025,[46.99,48.82,35.1,27.42,52.53],1.76],
    "PM":[2025,[22.07,26.6,18.75,17.39,16.28],4.82],
    "TXN":[2025,[31.7,35.82,23.91,17.22,22.5],2.67],
    "RTX":[2025,[36.53,32.26,37.78,28.58,33.39],3.49],
    "TMO":[2025,[32.47,31.41,34.21,31.22,34.04],2.88],
    "CRWD":[2026,[None,None,935.1,None,None],0.68],
    "MS":[2025,[17.36,15.82,17.94,13.63,12.09],-23.39],
    "IBM":[2025,[26.14,33.75,19.91,77.72,20.87],5.61],
    "CAT":[2025,[30.18,16.23,14.56,18.59,17.23],3.68],
    "AMAT":[2026,[29.68,26.04,21.43,16.02,11.83],2.4],
    "AMGN":[2025,[22.86,34.26,22.95,21.39,21.5],3.72],
    "NFLX":[2025,[36.18,43.74,39.4,29.21,52.16],4.5],
    "LRCX":[2026,[65.25,23.2,36.37,18.13,13.56],2.65],
    "GS":[2025,[16.98,13.99,16.86,11.37,6.32],-16.19],
    "WFC":[2025,[14.42,12.57,9.94,12.53,9.19],None],
    "LIN":[2025,[28.86,30.37,32.13,38.74,46.09],2.24],
    "DELL":[2026,[12.78,15.74,18,12.39,7.72],5.22],
    "PEP":[2025,[23.86,22.16,26.04,28.26,31.17],5.45],
    "MCD":[2025,[25.42,25.26,25.4,31.25,26.55],3.76],
    "BRO":[2025,[26.09,29.74,23.59,24.48,34.57],6.17],
    "MKC":[2025,[22.94,26.67,25.55,33.47,30.39],7.29],
    "NKE":[2026,[22.03,27.78,25.17,31.91,30.94],4.46],
    "DE":[2026,[37.48,24.82,15.72,10.23,16.8],1.28],
    "LOW":[2026,[22.58,21.16,16.38,20.36,18.83],6.53],
    "SBUX":[2026,[42.79,51.06,29.34,25.35,29.46],3.12],
    "BRK-B":[2025,[16.2,10.99,8.07,None,7.44],1.86],
    "LULU":[2026,[12.96,27.71,38.91,46.37,41.88],13.34],
}


from statistics import median
import xml.etree.ElementTree as ET
from urllib.error import HTTPError

@st.cache_resource
def sec_gate523():
    return Lock(),dict(next=0.)

def sec_bytes523(url,limit,shared=None):
    lock,gate=shared or sec_gate523()
    with lock:
        delay=gate["next"]-time.monotonic()
        if delay>1.5:
            raise OSError("SEC 요청 대기 중")
        if delay>0:
            time.sleep(delay)
        agent=os.getenv("SEC_USER_AGENT") or "StockBuyTimer/5.24 (https://stock-buy-timer-us-ant.streamlit.app/)"
        req=Request(url,headers={"User-Agent":agent,"Accept":"application/json, application/xml, text/xml, */*"})
        gate["next"]=time.monotonic()+.27
    # Reserve the request start under the shared lock. A slow download
    # must not block another visitor's unrelated request for its entire duration.
    try:
        with urlopen(req,timeout=9) as res:
            content=res.read(limit+1)
    except HTTPError as err:
        if err.code in (403,429):
            with lock:
                gate["next"]=max(gate["next"],time.monotonic()+60)
        raise
    if len(content)>limit:
        raise ValueError("공시 응답 용량 초과")
    return content

@st.cache_data(ttl=86400,show_spinner=False,max_entries=160)
def eps_facts523(cik):
    facts=sec57(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/EarningsPerShareDiluted.json")
    if int(facts["cik"])!=cik:
        raise ValueError("공시 기업 불일치")
    return facts["units"]["USD/shares"]

def fy_pe523(facts,hist):
    # Close is split adjusted, not dividend adjusted. Use each year's original
    # EPS, adjusting for splits after filing. Skip ambiguous split windows.
    bydate={}
    for f in facts:
        if f.get("form")!="10-K" or f.get("fp")!="FY":
            continue
        try:
            end=pd.Timestamp(f["end"])
            filing=pd.Timestamp(f["filed"])
            if not 330<=(end-pd.Timestamp(f["start"])).days<=380 or not 0<=(filing-end).days<=160:
                continue
            bydate.setdefault((end,filing),set()).add(number56(f.get("val")))
        except (KeyError,ValueError,TypeError):
            continue
    close=hist.copy().sort_index()
    close.index=pd.to_datetime(close.index).tz_localize(None).normalize()
    splits=close["Stock Splits"].dropna()
    splits=splits[splits>0]
    out={}
    for (end,filing),vals in sorted(bydate.items()):
        if len(vals)!=1 or not positive59(next(iter(vals))):
            continue
        if any((splits.index>end)&(splits.index<=filing)):
            continue
        series=close.loc[end-pd.Timedelta(days=7):end,"Close"].dropna()
        if len(series) and positive59(series.iloc[-1]):
            out[end.date().isoformat()]=float(series.iloc[-1])*float(splits[splits.index>filing].prod())/next(iter(vals))
    recent=sorted(set(k[0].date().isoformat() for k in bydate))[-5:]
    return [(day,out.get(day)) for day in recent]

@st.cache_data(ttl=43200,max_entries=150,show_spinner=False)
def history523(t,cik,asof):
    if not cik or t in SPECIAL57:
        return []
    try:
        facts=eps_facts523(cik)
        hist=yf.Ticker(t).history(period="10y",auto_adjust=False,actions=True,timeout=6)
        return fy_pe523(facts,hist)
    except Exception:
        return []

@st.cache_data(ttl=3600,max_entries=150,show_spinner=False)
def ttm523(t,day):
    try:
        ticker=yf.Ticker(t)
        cf=ticker.ttm_cashflow
        dt=max(cf.columns)
        end=pd.Timestamp(dt).date().isoformat()
        if not 0<=age59(end)<=190 or end>day:
            return None
        value=row56(cf,dt,"Free Cash Flow")
        if value is None:
            cfo=row56(cf,dt,"Operating Cash Flow")
            capex=row56(cf,dt,"Capital Expenditure")
            if None in (cfo,capex):
                return None
            value=cfo-abs(capex)
        info=ticker.info
        cap=positive59(info.get("marketCap"))
        if cap and info.get("financialCurrency")=="USD" and info.get("currency")=="USD" and day59(info.get("regularMarketTime"))==day:
            return value*100/cap,end
    except Exception:
        pass
    return None

def cycle523(t):
    if t in {"CAT","DE","CMI","GE","GEV","FDX","UPS","URI","PCAR","ETN","PH","HON","ITW","MMM","EMR","BA","UNP"}:
        return "높음","설비투자·주문 취소와 재고를 살펴보세요."
    if t in {"MU","NVDA","AMD","AMAT","LRCX","AVGO","TXN","INTC","QCOM","KLAC","ADI"}:
        return "높음","반도체 수요와 고객의 투자 주기에 민감해요."
    if t in BANK_CODES or t in {"MS","GS"}:
        return "높음","금리와 대출 연체율, 자본비율을 함께 보세요."
    sector=next((s for s,group in SECTOR_GROUPS516.items() if t in group),None)
    if sector in ("Energy","Materials"):
        return "높음","원자재 가격이 높을 때의 이익이 계속될지 확인하세요."
    if sector in ("Consumer Staples","Utilities","Health Care"):
        return "낮은 편","수요가 비교적 꾸준해도 원가와 규제에 따라 이익이 달라져요."
    if sector in ("Consumer Discretionary","Industrials"):
        return "중간~높음","소비나 기업 투자 둔화가 주문에 미치는 영향을 살펴보세요."
    if sector:
        return "중간","경기 외에 경쟁 구도와 이익 변동도 확인하세요."
    return "미분류","주요 고객과 매출 구조를 확인하세요."

def valuation523(d,report):
    t=d["ticker"]
    day=d.get("when") or ""
    seed=RATIOS523.get(t)
    history=[]
    source=""
    if not seed or (report and report[3]>seed[0]) or age59("2026-12-18")>130:
        history=history523(t,report[0] if report else None,day)
        source="SEC 연간 희석 EPS와 Yahoo Finance 결산일 직전 종가"
    if seed and sum(v is not None for _,v in history)<3:
        history=[(f"FY{seed[0]-i}",v) for i,v in reversed(list(enumerate(seed[1])))]
        source="Stock Analysis 결산 기준 · 2026-12-18 저장"
    usable=[v for _,v in history if positive59(v)]
    mid=median(usable) if len(usable)>=3 else None
    pe=positive59(d.get("pe"))
    gap=(pe/mid-1)*100 if pe and mid else None
    fc=d.get("forecast") or {}
    forecast=positive59(fc.get("avg"))
    future=d["price"]/forecast if (positive59(d.get("price")) and forecast and (not report or report[3]<2027)) else None
    skip=d.get("financial") or t in BANK_CODES|{"MS","GS","BRK-B"} or t in SECTOR_GROUPS516["Real Estate"]
    fcf=None
    basis="현금흐름 미확인"
    if skip:
        basis="금융·리츠 비교 제외"
    elif day=="2026-12-18" and seed and seed[2] is not None:
        fcf=seed[2]
        basis="12개월 · 2026-12-18 저장"
    elif day and 0<=age59(day)<=7:
        raw=ttm523(t,day)
        if raw:
            fcf,end=raw
            basis=f"{end}까지 12개월"
    cycle,guide=cycle523(t)
    times=lambda v:f"{v:.1f}배" if v else "—"
    if gap is None:
        summary="양수인 현재 PER과 결산 PER 3개 이상이 있어야 비교할 수 있어요."
    elif abs(gap)<0.05:
        summary="현재 PER이 과거 중앙값과 비슷해요."
    else:
        summary=f'현재 PER은 과거 중앙값보다 {abs(gap):.1f}% {"높아요" if gap>0 else "낮아요"}.'
        if gap>0 and d.get("high") and d["price"]<=d["high"]*.80:
            summary="고점에서 20% 이상 내렸지만 "+summary
        if gap<0 and cycle=="높음":
            summary+=" 경기 호황으로 이익이 일시적으로 커졌을 수도 있어요."
    info=[("현재 PER",times(pe),"최근 12개월 이익"),("결산 PER 중앙값",times(mid),f"최근 5개년 중 {len(usable)}개 유효"),
          ("중앙값 대비",f"{gap:+.1f}%" if gap is not None else "—","현재 PER 기준"),
          ("FY2027 예상 PER",times(future),"예상 EPS 기준"),("FCF 수익률",f"{fcf:.2f}%" if fcf is not None else "—",basis),
          ("경기 민감도",cycle,"업종·사업 기준 정성 평가")]
    cells="".join(f"<div><small>{k}</small><b>{v}</b><small>{txt}</small></div>" for k,v,txt in info)
    st.html("""<style>
    .val523{border:1px solid var(--rule);border-radius:16px;padding:17px 18px}
    .val523 .vc{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px 12px;margin:15px 0}
    .val523 b{display:block;font-size:21px;letter-spacing:-.6px}
    .val523 small{display:block;font-size:12px;color:var(--soft);line-height:1.55}
    .val523 .vc div{border-top:1px solid var(--rule);padding-top:9px}
    .val523 .vnote{border-left:3px solid #1aae99;padding-left:10px;font-size:14px}
    @container(max-width:530px){.val523 .vc{grid-template-columns:repeat(2,minmax(0,1fr))}
      .val523{padding:13px}.val523 b{font-size:19px}}
    </style>"""+f'<div class="f56"><div class="val523"><div class="band"><span class="head">밸류에이션 점검</span><small>점수와 별도</small></div><div class="vc">{cells}</div><div class="vnote">{summary} {guide}</div></div></div>')
    st.page_link(INSIDE_PAGE,label=f"{t} 내부자 매수 확인 →",query_params={"ticker":t})
    with st.expander("과거 PER과 계산 기준"):
        if history:
            st.write("　·　".join(f"{k} {times(v)}" for k,v in history))
            st.caption(source)
        st.caption("결산 시점 PER의 중앙값과 현재 PER을 비교해요. 적자·누락 연도는 제외해요. 과거 대비 차이는 주가 상승 여력이나 적정가가 아니에요. 예상 EPS는 공시와 기준이 다를 수 있어요.")
        st.caption("FCF 수익률은 최근 12개월 잉여현금흐름을 시가총액으로 나눈 값이에요. 배당률과는 달라요. 금융업과 리츠는 현금흐름 해석이 달라 제외해요. 경기 민감도는 업종과 주요 사업으로 정한 참고 분류예요.")
        if seed:
            st.markdown(f"[Stock Analysis · {t} 결산 지표](https://stockanalysis.com/stocks/{t.lower().replace('-','.')}/financials/ratios/)")


# Insider transactions are deliberately separate from the price/earnings score.
def date523(x):
    return datetime.strptime(x,"%Y-%m-%d").date()

def role523(title,director):
    title=re.sub(r"[^A-Z0-9]+"," ",title.upper()).strip()
    if re.search(r"\b(FORMER|DEPUTY|DIVISION|REGIONAL|SEGMENT|SUBSIDIARY|ASSISTANT|BUSINESS UNIT)\b",title):
        return "기타 임원"
    if re.search(r"\b(CEO|CHIEF EXECUTIVE OFFICER|PRINCIPAL EXECUTIVE OFFICER)\b",title):
        return "CEO"
    if re.search(r"\b(CFO|CHIEF FINANCIAL OFFICER|PRINCIPAL FINANCIAL OFFICER)\b",title):
        return "CFO"
    return "이사" if director else "기타 임원"

def form523(raw,ticker,cik,filed,link):
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("지원하지 않는 문서")
    root=ET.fromstring(raw)
    for node in root.iter():
        node.tag=node.tag.split("}")[-1]
    def value(n,k):
        return (n.findtext(k) or "").strip()
    def yes(v):
        return v.lower() in ("1","true","yes")
    def norm(s):
        return re.sub("[^A-Z0-9]","",s.upper())
    code=value(root,"documentType")
    stock=norm(value(root,"issuer/issuerTradingSymbol"))
    if (root.tag!="ownershipDocument" or code not in ("4","4/A")
        or int(value(root,"issuer/issuerCik"))!=int(cik)):
        raise ValueError("다른 공시")
    owners=root.findall("reportingOwner")
    doc=dict(amend=code=="4/A",filed=filed,url=link,rows=[],review="",people=set(),
             first=value(root,"dateOfOriginalSubmission"),period=value(root,"periodOfReport"))
    for person in owners:
        doc["people"].add(value(person,"reportingOwnerId/rptOwnerCik") or value(person,"reportingOwnerId/rptOwnerName"))
    if code=="4" and not any(value(x,"transactionCoding/transactionCode")=="P"
                             for x in root.findall("./nonDerivativeTable/nonDerivativeTransaction")):
        return doc
    if len(owners)!=1:
        doc["review"]="공동 신고 또는 신고인 확인 필요"
        return doc
    person=owners[0]
    name=value(person,"reportingOwnerId/rptOwnerName")
    rel="reportingOwnerRelationship/"
    title=value(person,rel+"officerTitle")
    director=yes(value(person,rel+"isDirector"))
    if not (director or yes(value(person,rel+"isOfficer")) or title):
        return doc
    if not name or stock!=norm(ticker):
        doc["review"]="신고인·주식 종류 확인 필요"
        return doc
    remarks=value(root,"remarks")
    if title.lower().startswith("see remark") and 0<len(remarks)<130:
        title=remarks
    role=role523(title,director)
    # Code P can also describe a private substitution across trusts.
    footnotes=" ".join(" ".join(f.itertext()) for f in root.findall("./footnotes/footnote"))
    if re.search(r"substitut(?:e|ion of) (?:assets|property)|power of substitution|exchange of assets of equivalent value",footnotes,re.I):
        doc["review"]="신탁 자산 교환 등 별도 검토"
        return doc
    for row in root.findall("./nonDerivativeTable/nonDerivativeTransaction"):
        if value(row,"transactionCoding/transactionCode")!="P" or value(row,"transactionAmounts/transactionAcquiredDisposedCode/value")!="A":
            continue
        security=value(row,"securityTitle/value")
        if (not re.search(r"\b(common|ordinary)\b",security,re.I)
            or re.search(r"preferred|units?|option|warrant|phantom|deferred|restricted|convertible|rights?",security,re.I)
            or yes(value(row,"transactionCoding/equitySwapInvolved"))):
            doc["review"]="일반 보통주 여부 확인 필요"
            continue
        shares=positive59(value(row,"transactionAmounts/transactionShares/value"))
        price=positive59(value(row,"transactionAmounts/transactionPricePerShare/value"))
        day=value(row,"transactionDate/value")
        own=value(row,"ownershipNature/directOrIndirectOwnership/value")
        if (not shares or not price or not math.isfinite(shares*price) or own not in ("D","I")
            or not day or date523(day)>date523(filed)):
            doc["review"]="단가·거래일·보유 방식 확인 필요"
            continue
        doc["rows"].append(dict(t=ticker,name=name,title=title,role=role,own=own,day=day,filed=filed,
            shares=shares,price=price,amount=shares*price,security=security,link=link,
            nature=value(row,"ownershipNature/natureOfOwnership/value")[:110],
            plan=yes(value(root,"aff10b5One")),owner=next(iter(doc["people"]))))
    return doc

@st.cache_data(ttl=1800,max_entries=150,show_spinner=False)
def filings523(cik):
    data=sec57(f"https://data.sec.gov/submissions/CIK{cik:010d}.json",6000000)
    return parse_list524(data,cik)

def parse_list524(data,cik):
    if int(data["cik"])!=cik:
        raise ValueError("CIK 불일치")
    recent=data["filings"]["recent"]
    if not recent["filingDate"] or not recent["form"]:
        raise ValueError("공시 없음")
    out=[]
    for i,form in enumerate(recent["form"]):
        if form in ("4","4/A"):
            out.append((recent["filingDate"][i],recent["accessionNumber"][i],recent["primaryDocument"][i],form))
    return sorted(out,reverse=True),min(recent["filingDate"]),bool(data["filings"].get("files")),datetime.now(timezone.utc).isoformat()

@st.cache_data(ttl=86400,max_entries=1200,show_spinner=False)
def read523(t,cik,day,accession,filename):
    raw=sec_bytes523(xml_url524(cik,accession,filename),1200000)
    return unpack524(pack524(raw,t,cik,day,accession))

def xml_url524(cik,accession,filename):
    name=filename.rsplit("/",1)[-1]
    if not re.fullmatch(r"\d{10}-\d\d-\d{6}",accession) or not re.fullmatch(r"[\w.-]+\.xml",name,re.I):
        raise ValueError("공시 경로 확인 필요")
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-','')}/{name}"

def reconcile523(docs,cut):
    # An amendment can correct a price, delete a trade, or supply only a partial
    # restatement. Keep it and matching originals out of the automated sums.
    changes=[d for d in docs if d["amend"]]
    rows,manual=[],[]
    for d in docs:
        related=any((not x["people"] or bool(d["people"]&x["people"])) and
            (x["first"]==d["filed"] or x["period"]==d["period"] or not x["first"]) for x in changes)
        if d["amend"] or related or d["review"]:
            manual.append((d["filed"],d["url"],"정정 공시·관련 원본" if d["amend"] or related else d["review"]))
        if not (d["amend"] or related):
            rows.extend(r for r in d["rows"] if r["day"]>=cut)
    return rows,manual

def cik523(t):
    if t=="XOM":
        return 2115436
    if t in EPS57:
        return int(EPS57[t][0])
    return int(ticker_map57()[t])

# 90-day Form 4 index. The dated boot snapshot contains public SEC data only.
# Each filing is keyed by immutable accession. Empty JSON objects are checked
# non-purchases. A missing entry is never treated as a negative result.
import zlib
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor

GROUP524=tuple(dict.fromkeys([*CAP_BASE511,"PEP","MCD","BRO","MKC","NKE","LULU"]))
BOOT524=(
    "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"
)
FILE524=SNAPSHOT_PATH.parent/"insiders_524.json"

def filing_url524(cik,acc):
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-','')}/{acc}-index.html"

def pack524(raw,t,cik,day,acc):
    # Company submissions also list forms filed as a shareholder of another issuer.
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("지원하지 않는 문서")
    root=ET.fromstring(raw)
    if root.tag=="ownershipDocument" and int(root.findtext('issuer/issuerCik'))!=cik:
        return {}
    d=form523(raw,t,cik,day,filing_url524(cik,acc))
    if not (d["rows"] or d["review"] or d["amend"]):
        return {}
    d["people"]=sorted(d["people"])
    return d

def unpack524(d):
    return dict(d,people=set(d["people"])) if d else None

def make_record524(t,old,cut,gate):
    cik=cik523(t)
    data=json.loads(sec_bytes523(f"https://data.sec.gov/submissions/CIK{cik:010d}.json",6000000,gate))
    forms,first,older,stamp=parse_list524(data,cik)
    files=[f for f in forms if f[0]>=cut]
    cache=old.get("docs",{})
    docs={a:cache[a] for _,a,_,_ in files if a in cache}
    fails=0
    for day,acc,name,kind in files:
        if acc in docs:
            continue
        try:
            url=xml_url524(cik,acc,name)
            docs[acc]=pack524(sec_bytes523(url,1200000,gate),t,cik,day,acc)
            fails=0
        except Exception:
            fails+=1
            if fails>=3 or gate[1]["next"]-time.monotonic()>1.5:
                break
    return dict(stamp=stamp,cut=cut,limited=bool(older and first>cut),files=files,docs=docs)

def summary524(rec,cut):
    files=[f for f in rec.get("files",[]) if f[0]>=cut]
    data=rec.get("docs",{})
    missed=[f for f in files if f[1] not in data]
    docs=[unpack524(data[a]) for _,a,_,_ in files if data.get(a)]
    rows,manual=reconcile523(docs,cut)
    if any(f[3]=="4/A" for f in missed):
        rows=[] # Unknown corrections can invalidate even a previously filed purchase.
    return rows,manual,len(files)-len(missed),len(files),bool(missed or rec.get("limited") or rec.get("cut","9999")>cut)

@st.cache_resource
def pool524():
    records=json.loads(zlib.decompress(b64decode(BOOT524)))
    try:
        disk=json.loads(FILE524.read_text(encoding="utf-8"))
        for t in GROUP524:
            if t in disk and disk[t]["stamp"]>records.get(t,{}).get("stamp",""):
                summary524(disk[t],disk[t]["cut"])
                records[t]=disk[t]
    except (ValueError,OSError,KeyError,TypeError,AttributeError):
        pass
    return dict(records=records,lock=Lock(),busy=False,done=0,errors=set(),retry=0)

def collect524(cut):
    pool=pool524()
    gate=sec_gate523()
    with pool["lock"]:
        if pool["busy"] or pool["retry"]>time.monotonic():
            return pool
        now=datetime.now(timezone.utc)
        def due(t):
            rec=pool["records"].get(t)
            if not rec or rec["cut"]>cut:
                return True
            wait=1800 if len(rec["docs"])<len(rec["files"]) else 6*3600
            return (now-datetime.fromisoformat(rec["stamp"])).total_seconds()>=wait
        todo=[t for t in GROUP524 if due(t)]
        if not todo:
            return pool
        pool.update(busy=True,done=0,count=len(todo),errors=set())
    # Only public data is shared. The worker never reads Streamlit session state.
    def update(t):
        try:
            result=make_record524(t,pool["records"].get(t,{}),cut,gate)
            with pool["lock"]:
                pool["records"][t]=result
        except Exception:
            with pool["lock"]:
                pool["errors"].add(t)
        finally:
            with pool["lock"]:
                pool["done"]+=1
    def run():
        try:
            with ThreadPoolExecutor(max_workers=3) as ex:
                list(ex.map(update,todo))
            FILE524.parent.mkdir(parents=True,exist_ok=True)
            with NamedTemporaryFile("w",encoding="utf-8",dir=FILE524.parent,delete=False) as f:
                json.dump(pool["records"],f,ensure_ascii=False)
            os.replace(f.name,FILE524)
        except OSError:
            pass # Ephemeral or read-only hosting still has a shared memory cache.
        finally:
            with pool["lock"]:
                pool.update(busy=False,retry=time.monotonic()+1800)
    Thread(target=run,name="sec-insider-refresh",daemon=True).start()
    return pool

def ranks524(records,cut,exec_only,direct,latest):
    totals={}
    checks={}
    for t in GROUP524:
        rec=records.get(t)
        if not rec:
            continue
        rows,manual,n,total,limited=summary524(rec,cut)
        checks[t]=(n,total,limited,manual)
        for r in rows:
            if r["plan"] or (direct and r["own"]!="D") or (exec_only and r["role"] not in ("CEO","CFO")):
                continue
            totals.setdefault(t,[]).append(r)
    ranks=[]
    for t,rows in totals.items():
        rows.sort(key=lambda r:(r["day"],r["amount"]),reverse=True)
        ranks.append((t,sum(r["amount"] for r in rows),rows[0]["day"],rows))
    ranks.sort(key=lambda r:(r[2],r[1]) if latest else (r[1],r[2]),reverse=True)
    return ranks,checks

def board524(pool,cut,today,exec_only,direct,latest,watch):
    with pool["lock"]:
        records=pool["records"].copy()
        busy=pool["busy"]
        errors=set(pool["errors"])
        done=pool["done"]
        count=pool.get("count",0)
    if watch and not busy:
        st.rerun()
    ranks,checks=ranks524(records,cut,exec_only,direct,latest)
    n=sum(c[0] for c in checks.values())
    total=sum(c[1] for c in checks.values())
    missing=[t for t in GROUP524 if t not in checks or checks[t][2]]
    stamps=[pd.Timestamp(v["stamp"]).tz_convert("Asia/Seoul") for v in records.values()]
    if busy:
        st.caption(f"새 공시 확인 중 · {done}/{count}개사　기존 결과부터 보여드려요.")
    if stamps:
        a,b=min(stamps).strftime("%m/%d %H:%M"),max(stamps).strftime("%m/%d %H:%M")
        st.caption(f"{len(ranks)} / {len(GROUP524)}개사 매수　·　최근 확인 {b} KST")
    if missing or errors:
        st.warning(f"확인 중이거나 갱신이 지연된 기업 {len(set(missing)|errors)}곳이 있어요. 확인된 내역만 합산했어요.")

    if exec_only and len(ranks)==1:
        st.caption("이사의 매수도 보려면 ‘임원·이사 전체’를 선택하세요.")
    if not ranks:
        st.info("확인한 공시 중 조건에 맞는 거래가 없어요. 직책이나 직접 보유 필터를 바꿔 보세요.")
    for i,(t,amount,last,rows) in enumerate(ranks,1):
        name=KOREAN_NAMES.get(t,NAMES516.get(t,t))
        people=len({r["owner"] for r in rows})
        roles=" · ".join(dict.fromkeys(r["role"] for r in rows))
        modes={"D":"직접","I":"간접"}
        kind="·".join(modes[k] for k in sorted({r["own"] for r in rows}))
        who=escape(rows[0]['name']) if people==1 else f"{people}명"
        with st.container(border=True):
            st.html(f"""<div class="f56"><div class="band"><b>{i}. {escape(name)} · {t}</b>
              <b style="font-size:19px;color:{ink517(80)}">≈ ${amount:,.0f}</b></div>
              <div class="sub" style="margin-top:7px">{roles} · {who}</div><div class="sub">{kind} 보유 · 최근 매수 {last}</div></div>""")
            with st.expander(f"거래 {len(rows)}건 · 매수 단가와 공시"):
                for r in rows:
                    inside_card523(r)
                st.page_link(COMPANY_PAGE,label=f"{t} 기업 분석 보기 →",query_params={"ticker":t,"via":"ranking"})
    st.caption(("직접 보유만" if direct else "가족 신탁 등 간접 보유 포함")+" · 사전 거래계획 표시 공시 제외")
    with st.expander(f"대상 기업과 조회 범위 · {n:,}/{total:,}건 확인"):
        if stamps:
            st.caption(f"미국 날짜 {cut} ~ {today} · 목록 확인 {a} ~ {b} KST")
        st.caption(f"{CAP_DAY511} 저장 시총 상위 50개사와 추가 6개사 · 미국 날짜 기준 최근 90일, 공시와 거래 모두 기간 내인 건만 합산해요.")
        st.write(" · ".join(GROUP524))
        st.caption("앱에서 순위 화면을 열 때 6시간 이상 지난 공시 목록을 갱신해요. 서버가 쉬는 동안에는 수집하지 않아요. 정정 공시와 관련 원본, 공동 신고 및 감지된 신탁 자산 교환은 자동 합계에서 보류해요.")
        if missing:
            st.write("일부 미확인　"+" · ".join(missing))
        if errors:
            st.write("갱신 실패 · 이전 자료가 있으면 유지　"+" · ".join(sorted(errors)))
        for t in GROUP524:
            if t in checks:
                for day,url,reason in checks[t][3]:
                    st.markdown(f"[{t} · {day} · {reason}]({url})")

def ranking524():
    today=pd.Timestamp.now(tz="America/New_York").date()
    cut=(today-timedelta(days=89)).isoformat()
    pool=collect524(cut)
    st.markdown("**최근 90일**　·　시총 상위 50개사 + 추가 6개사")
    role=st.radio("직책",["CEO·CFO","임원·이사 전체"],horizontal=True,label_visibility="collapsed",key="arole524")
    direct=st.checkbox("직접 보유만",value=False,key="adirect524")
    sort=st.radio("정렬",["매수액순","최근 매수순"],horizontal=True,label_visibility="collapsed",key="asort524")
    watch=pool["busy"]
    view=st.fragment(run_every=8 if watch else None)(board524)
    view(pool,cut,today,role=="CEO·CFO",direct,sort=="최근 매수순",watch)

def scan523(t,cut,limit=24):
    result=dict(t=t,rows=[],manual=[],read=0,total=0,notes=[],stamp="",url=f"https://www.sec.gov/edgar/browse/?CIK={t}&owner=include")
    try:
        cik=cik523(t)
        result["url"]=f"https://www.sec.gov/edgar/browse/?CIK={cik}&owner=include"
        forms,first,older,stamp=filings523(cik)
        result["stamp"]=pd.Timestamp(stamp).tz_convert("Asia/Seoul").strftime("%m/%d %H:%M")
    except Exception:
        result["notes"].append("SEC 목록 연결 실패 · 미확인")
        return result
    files=[f for f in forms if f[0]>=cut]
    result["total"]=len(files)
    if (older and first>cut) or len(files)>limit:
        result["notes"].append("일부 기간만 조회 · 최근 공시 우선")
    docs=[]
    pool=pool524()
    with pool["lock"]:
        saved=pool["records"].get(t,{}).get("docs",{})
    unknown_change=any(f[3]=="4/A" for f in files[limit:])
    start=time.monotonic()
    for day,acc,name,kind in files[:limit]:
        try:
            if acc in saved:
                doc=unpack524(saved[acc])
            elif time.monotonic()-start<=22:
                doc=read523(t,cik,day,acc,name)
            else:
                raise TimeoutError()
            if doc:
                docs.append(doc)
            result["read"]+=1
        except Exception:
            if kind=="4/A":
                unknown_change=True
    if result["read"]<min(limit,len(files)):
        result["notes"].append("미확인 원문 있음")
    result["rows"],result["manual"]=reconcile523(docs,cut)
    if unknown_change:
        result["rows"]=[]
        result["notes"].append("미확인 정정 공시 · 집계 보류")
    if result["manual"]:
        result["notes"].append("별도 검토 "+str(len(result["manual"]))+"건")
    return result

def inside_card523(r):
    title=escape(r["title"] or ("Director" if r["role"]=="이사" else "Officer"))
    qty=f'{r["shares"]:,.4f}'.rstrip("0").rstrip(".")
    unit=f'{r["price"]:,.5f}'.rstrip("0").rstrip(".")
    tags="직접 보유" if r["own"]=="D" else "간접 보유"
    if r.get("nature") and r["own"]=="I":
        tags+=" ("+escape(r["nature"])+")"
    if r["plan"]:
        tags+=" · 10b5-1 표시 공시"
    with st.container(border=True):
        st.html(f"""<div class="f56"><div class="band"><span class="head">{escape(r["t"])}　{r["role"]}</span>
          <b style="font-size:20px;color:{ink517(80)}">약 ${r['amount']:,.0f}</b></div>
          <div style="margin-top:8px">{escape(r["name"])} · {title}</div>
          <div class="sub">{tags} · {escape(r["security"])}</div>
          <div style="margin:9px 0 3px;font-weight:600">{qty}주 × ${unit}</div>
          <div class="sub">거래 {r['day']}　·　공시 {r['filed']}</div></div>""")
        st.markdown(f"[SEC 원문 ↗]({r['link']})")

def guide524():
    with st.expander("어떤 거래를 보여주나요?"):
        st.markdown("""**매수의 의미**　비파생 보통주의 유상 매수(P, 취득 A)를 봐요. 공개시장과 사적 매수가 모두 포함돼요. 매수 동기와 저평가 여부는 공시만으로 판단할 수 없어요.

**제외**　보상주식, 옵션 행사, 증여, 매도, 임원·이사가 아닌 대주주 단독 신고는 제외해요. 각주에서 신탁 자산 교환 표현을 감지하면 합계를 보류해요. 정정 공시와 연결된 원본, 공동 신고는 별도 검토로 보냅니다.

**읽는 법**　매수액은 공시 수량 × 단가예요. 평균 단가는 실제 총액과 차이가 날 수 있어요. 직접 보유도 개인 현금으로 산 거래인지 원문 각주를 확인하세요. 10b5-1 표시는 사전 거래계획 관련 공시 단위의 표시예요. 표시가 없다고 즉흥 매수를 뜻하지 않아요.

**범위**　자동 순위는 최근 90일, 기업 검색은 선택 기간 내 기업당 최신 24건을 확인해요. 기업 검색의 목록은 30분 동안 재사용하고 원문은 공시 번호별로 보관해요. 매수는 통상 2영업일 이내 신고하므로 시차가 있어요.

[SEC Form 4 안내](https://www.sec.gov/files/form4.pdf)""")

def insiders523():
    heading510("INSIDER BUYING","내부자 매수","미국 SEC Form 4 · 임원과 이사의 보통주 매수")
    universe=sorted(set([*CAP_BASE511,*EPS57,*CAP_MAP516]))
    def label(t):
        name=KOREAN_NAMES.get(t,NAMES516.get(t,EN516.get(t,"")))
        return t+" · "+name if name and name!=t else t
    state=st.session_state
    initial=st.query_params.get("ticker","").strip().upper()
    if initial:
        # Consume the deep link once. Clearing or changing a selection must stick.
        del st.query_params["ticker"]
        if initial in universe:
            state.picked524=[initial]
            state.mode524="기업 검색"
            state.pop("found523",None)
    mode=st.radio("조회 방식",["자동 순위","기업 검색"],horizontal=True,label_visibility="collapsed",key="mode524")
    if mode=="자동 순위":
        ranking524()
        guide524()
        return
    selected=list(state.get("picked524",[]))
    def pick():
        raw=state.get("add524")
        state.add524=None
        if raw:
            symbol=raw.strip().upper().replace(".","-")
            if not re.fullmatch(r"[A-Z]{1,6}(-[A-Z])?",symbol):
                state.pick_error524="목록에 없는 종목은 미국 티커로 입력해 주세요."
            elif symbol not in selected and len(selected)<3:
                state.picked524=[*selected,symbol]
                state.pop("found523",None)
    def remove(t):
        state.picked524=[x for x in selected if t and t!=x]
        state.pop("found523",None)
    if len(selected)<3:
        st.selectbox("기업 선택 · 최대 3개",[t for t in universe if t not in selected],index=None,
            format_func=label,accept_new_options=True,placeholder="기업명 검색 또는 미국 티커 입력",
            key="add524",on_change=pick)
    else:
        st.caption("3개사를 선택했어요. 다른 기업을 추가하려면 선택한 기업을 눌러 지워주세요.")
    if state.get("pick_error524"):
        st.warning(state.pop("pick_error524"))
    if selected:
        with st.container(horizontal=True,gap="small"):
            for t in selected:
                st.button(t+"  ×",on_click=remove,args=(t,),key="del524_"+t,help=label(t)+" 선택 해제")
            if len(selected)>1:
                st.button("전체 해제",on_click=remove,args=(None,),key="clear524")
    days=st.radio("거래 기간",[30,90,180],index=1,format_func=lambda n:f"{n}일",horizontal=True,key="look523")
    today=pd.Timestamp.now(tz="America/New_York").date()
    cut=(today-timedelta(days=days-1)).isoformat()
    query=(tuple(selected),cut)
    if st.button("매수 공시 조회",key="run523",type="primary",disabled=not selected):
        collected=[]
        for t in selected:
            with st.spinner(f"{t} · SEC 원문을 확인하고 있어요…"):
                collected.append(scan523(t,cut))
        st.session_state.found523=(query,collected)
    previous,results=st.session_state.get("found523",(None,[]))
    if previous!=query:
        st.caption("조회 버튼을 누르면 선택한 기업의 SEC 공시를 확인해요.")
    else:
        allrows=[r for item in results for r in item["rows"]]
        partial=any(d["notes"] for d in results)
        st.caption(f"미국 날짜 {cut} ~ {today} · 기업당 최신 공시 최대 24건")
        for item in results:
            status=" · ".join(item["notes"]) or "조회 완료"
            stamp=" · 목록 "+item["stamp"]+("" if "저장본" in item["stamp"] else " KST") if item["stamp"] else ""
            count=f'{item["read"]}/{item["total"]}건 확인' if item["stamp"] else "조회 불가"
            st.markdown(f'**{item["t"]}**　{count} · {status}{stamp}　[SEC 목록 ↗]({item["url"]})')
        if partial:
            st.warning("일부 자료는 확인이 필요해요. 표시 금액은 확인한 거래에 한하며 전체 매수액과 다를 수 있어요.")
        if any("미확인 원문 있음" in d["notes"] for d in results):
            st.caption("잠시 후 다시 조회하면 이미 읽은 공시는 캐시에서 가져오고, 누락된 원문은 다시 확인해요.")
        if allrows:
            scope=st.radio("직책",["임원·이사 전체","CEO·CFO"],horizontal=True,key="role523")
            own=st.checkbox("직접 보유만",value=True,key="own523")
            plan=st.checkbox("10b5-1 표시 공시 제외",value=True,key="plan523")
            ordering=st.radio("정렬",["거래일순","매수액순"],horizontal=True,key="sort523")
            filtered=[r for r in allrows if (not own or r["own"]=="D") and (not plan or not r["plan"]) and
                      (scope!="CEO·CFO" or r["role"] in ("CEO","CFO"))]
            filtered.sort(key=lambda r:(r["day"],r["amount"]) if ordering=="거래일순" else (r["amount"],r["day"]),reverse=True)
            if filtered:
                people=len({r["owner"] for r in filtered})
                st.caption(f'확인한 매수 {len(filtered)}건 · {people}명 · 합계 약 ${sum(r["amount"] for r in filtered):,.0f}')
                for r in filtered:
                    inside_card523(r)
            else:
                st.info(f"현재 필터에 맞는 매수는 없어요. 필터 적용 전 {len(allrows)}건이 있어요.")
        elif not partial:
            st.info("선택 기간의 확인한 공시에서 조건에 맞는 임원·이사 매수를 찾지 못했어요.")
        if any(d["manual"] for d in results):
            with st.expander("별도 검토할 공시"):
                for d in results:
                    for day,url,reason in d["manual"]:
                        st.markdown(f'[{d["t"]} · {day} · {reason}]({url})')
        st.caption("새 공시를 보려면 다시 조회하세요. 연결이 차단되면 SEC 목록 링크에서 직접 확인할 수 있어요.")
    if len(selected)==1 and selected[0] in set(CAP_BASE511)|set(SEED_CODES)|{"NKE","BRO","MKC","MCD","PEP","LULU"}:
        st.page_link(COMPANY_PAGE,label=f"{selected[0]} 기업 분석 보기 →",query_params={"ticker":selected[0],"via":"insiders"})
    guide524()
    with st.expander("실제 공시 읽어보기 · 나이키 CEO"):
        st.markdown("""**NKE · Elliott Hill**　2026년 4월 13일 클래스 B 보통주 23,660.235주를 평균 42.27달러에 직접 매수했어요. 약 100만 달러 규모예요.

4월 14일 최초 신고 후 4월 22일 가중평균 단가에 관한 정정 신고가 나왔어요. 두 공시를 합치면 같은 매수가 두 번 잡혀요. 위 조회 결과와 별개인 과거 사례예요.

[최초 공시](https://www.sec.gov/Archives/edgar/data/320187/000032018726000051/xslF345X06/form4.xml)　·　[정정 공시](https://www.sec.gov/Archives/edgar/data/320187/000032018726000053/xslF345X05/form4a.xml)""")

# Native Streamlit navigation can leave the overlay open on a touch device,
# especially when a visitor taps the already-active link.
touch524=st.components.v2.component("mobile_dismiss_524",html="<span></span>",
    js="""export default function(){
      const mobile=()=>matchMedia('(max-width: 768px)').matches ||
        (matchMedia('(pointer: coarse)').matches && innerWidth < 1024);
      const click=(event)=>{
        if(!mobile())return;
        const el=event.target;
        if(el.closest('[data-testid="stSidebarNavLink"]')){
          const close=()=>{
            const side=document.querySelector('[data-testid="stSidebar"][aria-expanded="true"]');
            side?.querySelector('[data-testid="stSidebarCollapseButton"] button')?.click();
          };
          setTimeout(close,75);
        }
        if(el.closest('[role="option"]')){
          const active=document.activeElement;
          if(active?.closest('[data-testid="stSelectbox"],[data-testid="stMultiSelect"]')){
            setTimeout(()=>{if(active===document.activeElement)active.blur()},90);
          }
        }
      };
      document.addEventListener("click",click,true);
      return ()=>document.removeEventListener("click",click,true);
    }""")

INSIDE_PAGE=st.Page(insiders523,title="내부자 매수",url_path="insiders")
SECTOR_PAGE=st.Page(sectors516,title="업종별 탐색",url_path="sectors")
MARKET_PAGE=st.Page(market_home,title="시장 현황",default=True)
TIMING_PAGE=st.Page(screen510,title="매수 타이밍",url_path="timing")
DIV_PAGE=st.Page(dividend_board510,title="배당 분석",url_path="dividends")
COMPANY_PAGE=st.Page(fundamentals56,title="기업 분석",url_path="company",visibility="hidden")
DIV_DETAIL=st.Page(dividend_detail510,title="배당 상세",url_path="income",visibility="hidden")
nav=st.navigation([MARKET_PAGE,TIMING_PAGE,DIV_PAGE,SECTOR_PAGE,INSIDE_PAGE,COMPANY_PAGE,DIV_DETAIL])
st.html(STYLE+icon_css520()+'<style>.st-key-touch524{display:none!important}</style>')
touch524(key="touch524")
if nav.url_path!="insiders":
    st.session_state.pop("picked524",None)
    st.session_state.pop("found523",None)
nav.run()
