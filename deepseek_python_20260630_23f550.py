"""
╔══════════════════════════════════════════════════════════════════════════════╗
║     NSE MASTER SCANNER V2 — STREAMLIT TRADING DASHBOARD                    ║
║     Price Action · Market Context · Risk Management · Live Trading Signals ║
╚══════════════════════════════════════════════════════════════════════════════╝

Install:
    pip install streamlit yfinance pandas numpy requests beautifulsoup4 plotly

Run:
    streamlit run nse_scanner_streamlit.py
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import time
import warnings
import re
from io import StringIO
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import altair as alt

warnings.filterwarnings("ignore")

# ═══════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ═══════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="NSE Master Scanner V2",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ═══════════════════════════════════════════════════════════════════════════
#  CSS STYLING
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #00d4ff, #7b2ffc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        padding: 1rem 0;
    }
    .metric-card {
        background: linear-gradient(135deg, #1e1e2f, #2d2d44);
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid rgba(255,255,255,0.1);
        margin: 0.5rem 0;
    }
    .p1-card {
        background: linear-gradient(135deg, #ff6b6b, #ee5a24);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        border-left: 5px solid #ffd700;
    }
    .p2-card {
        background: linear-gradient(135deg, #f9ca24, #f0932b);
        padding: 1rem;
        border-radius: 10px;
        color: #1a1a2e;
        border-left: 5px solid #ffd700;
    }
    .p3-card {
        background: linear-gradient(135deg, #4834d4, #6c5ce7);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        border-left: 5px solid #a29bfe;
    }
    .trade-signal {
        background: #1e1e2f;
        padding: 1.2rem;
        border-radius: 10px;
        border-left: 5px solid #00d4ff;
        margin: 0.5rem 0;
    }
    .risk-badge {
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .risk-low { background: #00b894; color: white; }
    .risk-medium { background: #fdcb6e; color: #1a1a2e; }
    .risk-high { background: #e17055; color: white; }
    div[data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 700 !important;
    }
    .stButton > button {
        width: 100%;
        background: linear-gradient(90deg, #00d4ff, #7b2ffc);
        color: white;
        font-weight: 600;
        border: none;
        padding: 0.75rem;
    }
    .stButton > button:hover {
        transform: scale(1.02);
        transition: 0.2s;
    }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════════════════
PERIOD = "2y"
MIN_BASE_DAYS = 120
MAX_BASE_WIDTH_PCT = 35
MIN_FALL_FROM_PEAK_PCT = 15
NEAR_BREAKOUT_PCT = 8
VOL_SPIKE_MULT = 1.8
MIN_VOL_SPIKES = 2
BREAKOUT_VOL_MULT = 2.0
MAX_PE = 60
MAX_PEG = 1.5
MIN_ROE = 10
MIN_ROCE = 10
MIN_EPS_GROWTH = 10
MIN_REVENUE_GROWTH = 10
MIN_PROFIT_MARGIN = 5
SL_BUFFER_PCT = 3.0
MIN_RR_RATIO = 1.5
BREAKOUT_LOOKBACK_DAYS = 10
TARGET1_RR = 2.0
TARGET2_RR = 3.5
OBV_LOOKBACK = 30
DELAY_SCREENER = 1.5
DELAY_YFINANCE = 0.3

# ═══════════════════════════════════════════════════════════════════════════
#  SECTOR MAP
# ═══════════════════════════════════════════════════════════════════════════
SECTOR_MAP = {
    "HDFCBANK":"Banking","ICICIBANK":"Banking","SBIN":"Banking","KOTAKBANK":"Banking",
    "AXISBANK":"Banking","INDUSINDBK":"Banking","BANKBARODA":"Banking","PNB":"Banking",
    "CANBK":"Banking","UNIONBANK":"Banking","IDFCFIRSTB":"Banking","FEDERALBNK":"Banking",
    "AUBANK":"Banking","RBLBANK":"Banking","BANDHANBNK":"Banking",
    "BAJFINANCE":"NBFC","CHOLAFIN":"NBFC","SHRIRAMFIN":"NBFC","MUTHOOTFIN":"NBFC",
    "MANAPPURAM":"NBFC","LICHSGFIN":"NBFC","AAVAS":"NBFC","APTUS":"NBFC",
    "HOMEFIRST":"NBFC","CANFINHOME":"NBFC","POONAWALLA":"NBFC","CREDITACC":"NBFC",
    "SBILIFE":"Insurance","HDFCLIFE":"Insurance","ICICIPRULI":"Insurance",
    "ICICIGI":"Insurance","STARHEALTH":"Insurance","NIACL":"Insurance",
    "BAJAJFINSV":"Financial Services","HDFCAMC":"Financial Services",
    "NIPPONLIFE":"Financial Services","UTIAMC":"Financial Services",
    "CAMS":"Financial Services","CDSL":"Financial Services","BSE":"Financial Services",
    "MCX":"Financial Services","ANGELONE":"Financial Services","MOTILALOFS":"Financial Services",
    "360ONE":"Financial Services","ABCAPITAL":"Financial Services",
    "RECLTD":"Power Finance","PFC":"Power Finance","IRFC":"Power Finance","HUDCO":"Power Finance",
    "TCS":"IT","INFY":"IT","HCLTECH":"IT","WIPRO":"IT","TECHM":"IT","LTIM":"IT",
    "MPHASIS":"IT","PERSISTENT":"IT","COFORGE":"IT","ZENSARTECH":"IT",
    "KPITTECH":"IT","LTTS":"IT","TATAELXSI":"IT","OFSS":"IT","CYIENT":"IT",
    "INTELLECT":"IT","MASTEK":"IT","HAPPYMINDS":"IT","TANLA":"IT",
    "NEWGEN":"IT","ROUTE":"IT",
    "HINDUNILVR":"FMCG","ITC":"FMCG","NESTLEIND":"FMCG","BRITANNIA":"FMCG",
    "TATACONSUM":"FMCG","DABUR":"FMCG","MARICO":"FMCG","GODREJCP":"FMCG",
    "EMAMILTD":"FMCG","BAJAJCON":"FMCG","COLPAL":"FMCG",
    "TRENT":"Retail","DMART":"Retail","SHOPERSTOP":"Retail","ABFRL":"Retail",
    "PAGEIND":"Retail","MANYAVAR":"Retail","ZOMATO":"Consumer Tech",
    "NYKAA":"Consumer Tech","POLICYBZR":"Consumer Tech",
    "JUBLFOOD":"QSR","DEVYANI":"QSR","SAPPHIRE":"QSR","WESTLIFE":"QSR",
    "SUNPHARMA":"Pharma","CIPLA":"Pharma","DRREDDY":"Pharma","DIVISLAB":"Pharma",
    "TORNTPHARM":"Pharma","ALKEM":"Pharma","AJANTPHARM":"Pharma","IPCA":"Pharma",
    "IPCALAB":"Pharma","LAURUS":"Pharma","GRANULES":"Pharma","NATCOPHARM":"Pharma",
    "GLENMARK":"Pharma","AUROPHARMA":"Pharma","BIOCON":"Pharma","ABBOTINDIA":"Pharma",
    "PFIZER":"Pharma","SANOFI":"Pharma","GLAXO":"Pharma","SEQUENT":"Pharma",
    "SYNGENE":"Pharma","SUVEN":"Pharma","ERIS":"Pharma","JBCHEPHARM":"Pharma",
    "MARUTI":"Auto","TATAMOTORS":"Auto","BAJAJ-AUTO":"Auto","HEROMOTOCO":"Auto",
    "EICHERMOT":"Auto","MAHINDRA":"Auto","ESCORTS":"Auto","TIINDIA":"Auto",
    "BHARATFORG":"Auto Ancillary","MOTHERSON":"Auto Ancillary","BOSCHLTD":"Auto Ancillary",
    "EXIDEIND":"Auto Ancillary","AMARARAJA":"Auto Ancillary","MINDA":"Auto Ancillary",
    "SUNDRMFAST":"Auto Ancillary","SCHAEFFLER":"Auto Ancillary","SONACOMS":"Auto Ancillary",
    "ENDURANCE":"Auto Ancillary","SUPRAJIT":"Auto Ancillary","GABRIEL":"Auto Ancillary",
    "LT":"Capital Goods","SIEMENS":"Capital Goods","HAVELLS":"Capital Goods",
    "ABB":"Capital Goods","CUMMINSIND":"Capital Goods","THERMAX":"Capital Goods",
    "BHEL":"Capital Goods","BEL":"Defence","HAL":"Defence","BEML":"Defence",
    "MTAR":"Defence","PARAS":"Defence","SOLARINDS":"Defence","COCHINSHIP":"Defence",
    "GRSE":"Defence","MAZAGON":"Defence",
    "RVNL":"Railways","IRCON":"Railways","NBCC":"Railways","RITES":"Railways",
    "IRCTC":"Railways","TITAGARH":"Railways","TEXRAIL":"Railways",
    "RELIANCE":"Oil & Gas","ONGC":"Oil & Gas","BPCL":"Oil & Gas","IOC":"Oil & Gas",
    "HINDPETRO":"Oil & Gas","MRPL":"Oil & Gas","CPCL":"Oil & Gas",
    "PETRONET":"Oil & Gas","GSPL":"Oil & Gas","MGL":"Oil & Gas","IGL":"Oil & Gas",
    "GUJGASLTD":"Oil & Gas","AEGISLOG":"Oil & Gas",
    "TATAPOWER":"Power","ADANIGREEN":"Power","TORNTPOWER":"Power","CESC":"Power",
    "NHPC":"Power","SJVN":"Power","NTPC":"Power","POWERGRID":"Power",
    "IREDA":"Power","INOXGREEN":"Power","SUZLON":"Power",
    "TATASTEEL":"Metals","JSWSTEEL":"Metals","SAIL":"Metals","JSPL":"Metals",
    "HINDALCO":"Metals","NALCO":"Metals","NATIONALUM":"Metals","VEDL":"Metals",
    "HINDZINC":"Metals","HINDCOPPER":"Metals","NMDC":"Metals","MOIL":"Metals",
    "GPIL":"Metals","GALLANTT":"Metals","WELSPUN":"Metals","RATNAMANI":"Metals",
    "APLAPOLLO":"Metals",
    "ULTRACEMCO":"Cement","SHREECEM":"Cement","ACC":"Cement","AMBUJACEM":"Cement",
    "DALMIA":"Cement","JKCEMENT":"Cement","RAMCOCEM":"Cement","HEIDELBERG":"Cement",
    "BIRLACORPN":"Cement",
    "PIDILITIND":"Chemicals","ATUL":"Chemicals","DEEPAKNTR":"Chemicals",
    "NAVINFLUOR":"Chemicals","ALKYLAMINE":"Chemicals","CLEAN":"Chemicals",
    "FINEORG":"Chemicals","NOCIL":"Chemicals","GHCL":"Chemicals",
    "VINATI":"Chemicals","GALAXYSURF":"Chemicals","SRF":"Chemicals",
    "AARTI":"Chemicals","TATACHEMICALS":"Chemicals","HSCL":"Chemicals",
    "PIIND":"Agri","RALLIS":"Agri","SUMITCHEM":"Agri","DHANUKA":"Agri",
    "COROMANDEL":"Agri","GNFC":"Agri","UPL":"Agri","BAYER":"Agri",
    "DLF":"Real Estate","GODREJPROP":"Real Estate","OBEROIRLTY":"Real Estate",
    "PRESTIGE":"Real Estate","PHOENIXLTD":"Real Estate","SOBHA":"Real Estate",
    "MACROTECH":"Real Estate","BRIGADE":"Real Estate","KOLTEPATIL":"Real Estate",
    "BHARTIARTL":"Telecom","IDEA":"Telecom","INDUS":"Telecom",
    "ZEEL":"Media","PVRINOX":"Media","NAZARA":"Media",
    "TITAN":"Consumer Durables","VOLTAS":"Consumer Durables","BLUESTAR":"Consumer Durables",
    "WHIRLPOOL":"Consumer Durables","SYMPHONY":"Consumer Durables",
    "DIXONTECH":"Electronics","AMBER":"Electronics","KAYNES":"Electronics",
    "BALRAMCHIN":"Sugar","TRIVENI":"Sugar","RENUKA":"Sugar",
    "EID":"Sugar","UTTAMSUGAR":"Sugar","DHAMPUR":"Sugar",
    "DELHIVERY":"Logistics","CONCOR":"Logistics","GATEWAY":"Logistics",
    "ALLCARGO":"Logistics","GDL":"Logistics","MAPMYINDIA":"Tech",
    "ASIANPAINT":"Paints","BERGER":"Paints","KANSAINER":"Paints","AKZO":"Paints",
    "CASTROLIND":"Lubricants","GULFOILLUB":"Lubricants","REDINGTON":"Distribution",
    "MCDOWELL-N":"Beverages","SAREGAMA":"Entertainment","TIPS":"Entertainment",
}

def get_sector(sym: str) -> str:
    return SECTOR_MAP.get(sym, "Others")

# ═══════════════════════════════════════════════════════════════════════════
#  MARKET CONTEXT ANALYSIS (NEW)
# ═══════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=300)
def get_market_context():
    """Analyze overall market conditions"""
    try:
        # Get Nifty 50 data
        nifty = yf.Ticker("^NSEI")
        df = nifty.history(period="1y")
        
        if df.empty:
            return {"status": "NEUTRAL", "trend": "Unknown", "vix": 15, "message": "Data unavailable"}
        
        close = df["Close"]
        ema50 = close.ewm(span=50, adjust=False).mean()
        ema200 = close.ewm(span=200, adjust=False).mean()
        
        current = close.iloc[-1]
        pct_above_50 = ((current - ema50.iloc[-1]) / ema50.iloc[-1]) * 100
        pct_above_200 = ((current - ema200.iloc[-1]) / ema200.iloc[-1]) * 100
        
        # Trend strength
        if current > ema50.iloc[-1] and current > ema200.iloc[-1] and pct_above_50 > 2:
            trend = "STRONG UPTREND"
            status = "BULLISH"
        elif current > ema50.iloc[-1] and current > ema200.iloc[-1]:
            trend = "UPTREND"
            status = "BULLISH"
        elif current < ema50.iloc[-1] and current < ema200.iloc[-1]:
            trend = "DOWNTREND"
            status = "BEARISH"
        else:
            trend = "CONSOLIDATION"
            status = "NEUTRAL"
        
        # VIX approximation from Nifty volatility
        returns = close.pct_change().dropna()
        vix = round(returns.std() * np.sqrt(252) * 100, 1)
        
        # Support/Resistance levels
        recent_high = close.iloc[-60:].max()
        recent_low = close.iloc[-60:].min()
        
        return {
            "status": status,
            "trend": trend,
            "vix": vix,
            "nifty": round(current, 2),
            "ema50": round(ema50.iloc[-1], 2),
            "ema200": round(ema200.iloc[-1], 2),
            "pct_above_50": round(pct_above_50, 1),
            "pct_above_200": round(pct_above_200, 1),
            "recent_high": round(recent_high, 2),
            "recent_low": round(recent_low, 2),
            "message": f"Market is in {status.lower()} phase with {trend.lower()}",
            "trading_condition": "FAVORABLE" if status == "BULLISH" and vix < 20 else "CAUTIOUS" if status == "NEUTRAL" else "UNFAVORABLE"
        }
    except:
        return {"status": "NEUTRAL", "trend": "Unknown", "vix": 15, "message": "Data unavailable", "trading_condition": "UNKNOWN"}

# ═══════════════════════════════════════════════════════════════════════════
#  NIFTY 500 SYMBOLS
# ═══════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=3600)
def get_nifty500_symbols() -> list:
    try:
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.nseindia.com/",
        })
        session.get("https://www.nseindia.com", timeout=10)
        time.sleep(2)
        r = session.get(
            "https://archives.nseindia.com/content/indices/ind_nifty500list.csv",
            timeout=15
        )
        if r.status_code == 200:
            df = pd.read_csv(StringIO(r.text))
            return df["Symbol"].dropna().tolist()
    except:
        pass
    
    # Fallback symbols
    syms = list(SECTOR_MAP.keys()) + [
        "RELIANCE","HDFCBANK","ICICIBANK","INFY","TCS","SBIN","HINDUNILVR",
        "BHARTIARTL","KOTAKBANK","ITC","LT","AXISBANK","MARUTI","SUNPHARMA",
        "BAJFINANCE","TITAN","ASIANPAINT","NESTLEIND","POWERGRID","NTPC"
    ]
    return list(dict.fromkeys(syms))

# ═══════════════════════════════════════════════════════════════════════════
#  SCREENER.IN SCRAPER
# ═══════════════════════════════════════════════════════════════════════════
_screener_session = None

def get_screener_session():
    global _screener_session
    if _screener_session is None:
        _screener_session = requests.Session()
        _screener_session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-IN,en;q=0.5",
            "Referer": "https://www.screener.in/",
        })
    return _screener_session

def parse_number(text: str):
    if not text:
        return None
    text = text.strip().replace(",", "").replace("%", "").replace("Cr", "").replace("₹","").strip()
    neg = text.startswith("-") or text.startswith("−")
    text = text.lstrip("-−").strip()
    try:
        return -float(text) if neg else float(text)
    except:
        return None

def scrape_screener(symbol: str) -> dict:
    result = {}
    session = get_screener_session()
    
    for suffix in ["/consolidated/", "/"]:
        try:
            url = f"https://www.screener.in/company/{symbol}{suffix}"
            r = session.get(url, timeout=12)
            if r.status_code != 200:
                continue
            
            soup = BeautifulSoup(r.text, "html.parser")
            
            ratios_ul = soup.find("ul", id="top-ratios")
            if ratios_ul:
                for li in ratios_ul.find_all("li"):
                    spans = li.find_all("span")
                    if len(spans) >= 2:
                        key = spans[0].get_text(strip=True).lower()
                        value = spans[-1].get_text(strip=True)
                        num = parse_number(value)
                        if "p/e" in key: result["pe"] = num
                        elif "roe" in key: result["roe"] = num
                        elif "roce" in key: result["roce"] = num
                        elif "market cap" in key: result["market_cap"] = num
                        elif "book value" in key: result["book_value"] = num
            
            for a in soup.find_all("a", href=True):
                if "/industry/" in a["href"] or "/sector/" in a["href"]:
                    result.setdefault("industry", a.get_text(strip=True))
            
            tables = soup.find_all("table", class_=re.compile("data-table|ranges-table", re.I))
            for table in tables:
                rows = table.find_all("tr")[1:]
                for row in rows:
                    cells = row.find_all(["td","th"])
                    if not cells:
                        continue
                    label = cells[0].get_text(strip=True).lower()
                    vals = [c.get_text(strip=True) for c in cells[1:]]
                    
                    if "sales" in label or "revenue" in label:
                        if len(vals) >= 2:
                            v_curr = parse_number(vals[-1])
                            v_prev = parse_number(vals[-2])
                            if v_curr and v_prev and v_prev != 0:
                                result["revenue_growth"] = (v_curr - v_prev) / abs(v_prev) * 100
                            if v_curr:
                                result["revenue_ttm"] = v_curr
                    
                    elif "net profit" in label or "pat" in label:
                        if len(vals) >= 2:
                            v_curr = parse_number(vals[-1])
                            v_prev = parse_number(vals[-2])
                            if v_curr and v_prev and v_prev != 0:
                                result["profit_growth"] = (v_curr - v_prev) / abs(v_prev) * 100
                    
                    elif "eps" in label and len(vals) >= 2:
                        v_curr = parse_number(vals[-1])
                        if v_curr:
                            result["eps"] = v_curr
                        if v_curr and len(vals) >= 2:
                            v_prev = parse_number(vals[-2])
                            if v_prev and v_prev != 0:
                                result["eps_growth"] = (v_curr - v_prev) / abs(v_prev) * 100
                    
                    elif "opm" in label and len(vals) >= 1:
                        result["opm"] = parse_number(vals[-1])
            
            rev = result.get("revenue_ttm")
            pft = result.get("net_profit_ttm")
            if rev and pft and rev != 0:
                result["net_margin"] = pft / rev * 100
            
            pe = result.get("pe")
            epsg = result.get("eps_growth")
            if pe and epsg and epsg > 0:
                result["peg"] = pe / epsg
            
            if result:
                return result
        except:
            continue
    return result

# ═══════════════════════════════════════════════════════════════════════════
#  TECHNICAL INDICATORS
# ═══════════════════════════════════════════════════════════════════════════
def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def compute_ema(series, span):
    return series.ewm(span=span, adjust=False).mean()

def compute_obv(close, volume):
    direction = np.sign(close.diff()).fillna(0)
    return (direction * volume).cumsum()

def compute_adx(high, low, close, period=14):
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    
    dm_plus = ((high - high.shift()) > (low.shift() - low)).astype(float) * (high - high.shift()).clip(lower=0)
    dm_minus = ((low.shift() - low) > (high - high.shift())).astype(float) * (low.shift() - low).clip(lower=0)
    
    atr = tr.ewm(span=period, adjust=False).mean()
    di_plus = 100 * dm_plus.ewm(span=period, adjust=False).mean() / atr.replace(0, np.nan)
    di_minus = 100 * dm_minus.ewm(span=period, adjust=False).mean() / atr.replace(0, np.nan)
    dx = 100 * (di_plus - di_minus).abs() / (di_plus + di_minus).replace(0, np.nan)
    return dx.ewm(span=period, adjust=False).mean()

def obv_slope(obv_series, lookback=30):
    if len(obv_series) < lookback:
        return 0.0
    recent = obv_series.iloc[-lookback:].values
    x = np.arange(len(recent))
    try:
        slope = np.polyfit(x, recent, 1)[0]
        mean_obv = np.mean(np.abs(recent))
        return (slope / mean_obv * 100) if mean_obv != 0 else 0.0
    except:
        return 0.0

# ═══════════════════════════════════════════════════════════════════════════
#  FLAT BASE DETECTION
# ═══════════════════════════════════════════════════════════════════════════
def detect_flat_base(df):
    result = {
        "has_base": False,
        "base_days": 0,
        "box_top": 0.0,
        "box_bottom": 0.0,
        "base_width_pct": 0.0,
        "fall_from_peak_pct": 0.0,
        "vol_spikes": 0,
        "peak_price": 0.0,
        "base_start_date": None,
    }
    
    if df is None or len(df) < MIN_BASE_DAYS:
        return result
    
    close = df["Close"].values
    high_s = df["High"].values
    low_s = df["Low"].values
    vol = df["Volume"].values
    
    peak_idx = np.argmax(high_s)
    peak_price = high_s[peak_idx]
    
    post_peak = df.iloc[peak_idx:]
    if len(post_peak) < MIN_BASE_DAYS:
        return result
    
    base_highs = post_peak["High"].values
    base_lows = post_peak["Low"].values
    base_vols = post_peak["Volume"].values
    
    box_top = np.max(base_highs)
    box_bottom = np.min(base_lows)
    
    if box_bottom <= 0:
        return result
    
    base_width_pct = ((box_top - box_bottom) / box_bottom) * 100
    fall_from_peak = ((peak_price - box_top) / peak_price) * 100
    
    if base_width_pct > MAX_BASE_WIDTH_PCT or fall_from_peak < MIN_FALL_FROM_PEAK_PCT:
        return result
    
    base_days = len(post_peak)
    avg_vol_20 = np.mean(base_vols[-20:]) if len(base_vols) >= 20 else np.mean(base_vols)
    vol_spikes = int(np.sum(base_vols > avg_vol_20 * VOL_SPIKE_MULT))
    
    result.update({
        "has_base": True,
        "base_days": base_days,
        "box_top": round(box_top, 2),
        "box_bottom": round(box_bottom, 2),
        "base_width_pct": round(base_width_pct, 1),
        "fall_from_peak_pct": round(fall_from_peak, 1),
        "vol_spikes": vol_spikes,
        "peak_price": round(peak_price, 2),
        "base_start_date": str(post_peak.index[0].date()),
    })
    
    return result

# ═══════════════════════════════════════════════════════════════════════════
#  TRADE SETUP CALCULATOR
# ═══════════════════════════════════════════════════════════════════════════
def classify_trade_stage(current_price, box_top, box_bottom, breakout_confirmed, days_since_breakout):
    if box_top <= 0 or box_bottom <= 0:
        return "Stage 0 | WATCH"
    
    pct_above_box = ((current_price - box_top) / box_top) * 100
    pct_to_box = ((box_top - current_price) / box_top) * 100
    
    if breakout_confirmed:
        if pct_above_box > 15:
            return "Stage 4 | EXTENDED"
        elif days_since_breakout <= BREAKOUT_LOOKBACK_DAYS:
            return "Stage 3 | BREAKOUT 🚀"
        else:
            return "Stage 3 | POST-BREAKOUT"
    else:
        if pct_to_box <= NEAR_BREAKOUT_PCT:
            return "Stage 2 | PRE-BREAKOUT ⚡"
        else:
            return "Stage 1 | ACCUMULATION"

def calculate_trade_setup(current_price, box_top, box_bottom, high_52w, stage):
    setup = {
        "entry": None,
        "stop_loss": None,
        "target1": None,
        "target2": None,
        "rr_ratio": None,
        "risk_pct": None,
        "upside_pct": None,
        "entry_type": None,
    }
    
    if not all([box_top, box_bottom, current_price]):
        return setup
    
    if "BREAKOUT" in stage and "PRE" not in stage:
        entry = current_price
        setup["entry_type"] = "MARKET / CMP"
    elif "PRE-BREAKOUT" in stage:
        entry = round(box_top * 1.005, 2)
        setup["entry_type"] = "BUY-STOP above box"
    else:
        entry = round(box_top * 1.005, 2)
        setup["entry_type"] = "LIMIT at breakout"
    
    sl = round(box_bottom * (1 - SL_BUFFER_PCT / 100), 2)
    risk = entry - sl
    
    if risk <= 0:
        return setup
    
    t1 = round(entry + TARGET1_RR * risk, 2)
    t2 = round(entry + TARGET2_RR * risk, 2)
    
    if high_52w and high_52w > t1:
        t2 = max(t2, round(high_52w * 1.05, 2))
    
    rr = round((t1 - entry) / risk, 2)
    risk_pct = round((risk / entry) * 100, 2)
    upside_pct = round(((t1 - entry) / entry) * 100, 2)
    
    setup.update({
        "entry": entry,
        "stop_loss": sl,
        "target1": t1,
        "target2": t2,
        "rr_ratio": rr,
        "risk_pct": risk_pct,
        "upside_pct": upside_pct,
    })
    return setup

def detect_breakout(df, box_top, avg_vol_20, lookback=BREAKOUT_LOOKBACK_DAYS):
    if df is None or len(df) < lookback + 5 or box_top <= 0:
        return False, 0, 0.0
    
    recent = df.iloc[-lookback:]
    for i in range(len(recent) - 1, -1, -1):
        row = recent.iloc[i]
        close = row.get("Close", 0)
        vol = row.get("Volume", 0)
        
        if close > box_top:
            vol_ratio = (vol / avg_vol_20) if avg_vol_20 > 0 else 0
            if vol_ratio >= BREAKOUT_VOL_MULT:
                return True, len(recent) - 1 - i, round(vol_ratio, 2)
    return False, 0, 0.0

def check_smart_money(df):
    result = {
        "obv_slope": 0.0,
        "obv_accumulation": False,
        "up_vol_vs_down_vol": 0.0,
        "avg_close_position": 0.0,
        "smart_money_score": 0,
        "smart_money_signal": "NEUTRAL",
    }
    
    if df is None or len(df) < 30:
        return result
    
    try:
        close = df["Close"]
        volume = df["Volume"]
        high = df["High"]
        low = df["Low"]
        
        obv = compute_obv(close, volume)
        slope = obv_slope(obv, OBV_LOOKBACK)
        result["obv_slope"] = round(slope, 4)
        
        price_change_30d = ((close.iloc[-1] - close.iloc[-OBV_LOOKBACK]) / close.iloc[-OBV_LOOKBACK]) * 100
        if slope > 0 and abs(price_change_30d) < 10:
            result["obv_accumulation"] = True
        
        recent_30 = df.iloc[-30:]
        up_days = recent_30[recent_30["Close"] > recent_30["Open"]]
        down_days = recent_30[recent_30["Close"] < recent_30["Open"]]
        up_vol = up_days["Volume"].sum()
        down_vol = down_days["Volume"].sum()
        uv_ratio = round(up_vol / down_vol, 2) if down_vol > 0 else 1.0
        result["up_vol_vs_down_vol"] = uv_ratio
        
        recent_20 = df.iloc[-20:]
        day_range = recent_20["High"] - recent_20["Low"]
        close_pos = (recent_20["Close"] - recent_20["Low"]) / day_range.replace(0, np.nan)
        result["avg_close_position"] = round(close_pos.mean(), 2)
        
        sm_score = 0
        if slope > 0.1: sm_score += 2
        if slope > 0.5: sm_score += 1
        if result["obv_accumulation"]: sm_score += 3
        if uv_ratio > 1.2: sm_score += 2
        if uv_ratio > 1.5: sm_score += 1
        if result["avg_close_position"] > 0.6: sm_score += 2
        
        result["smart_money_score"] = sm_score
        if sm_score >= 6: result["smart_money_signal"] = "STRONG ACCUMULATION 🐋"
        elif sm_score >= 4: result["smart_money_signal"] = "ACCUMULATION ✓"
        elif sm_score >= 2: result["smart_money_signal"] = "MILD ACCUMULATION"
        else: result["smart_money_signal"] = "NEUTRAL / DISTRIBUTION"
    except:
        pass
    return result

def fundamental_score(fd):
    score = 0
    flags = []
    
    pe = fd.get("pe")
    if pe:
        if pe < 20: score += 12; flags.append("P/E<20✓")
        elif pe < 35: score += 8; flags.append("P/E OK")
        elif pe < 60: score += 4
        else: flags.append("P/E High!")
    
    peg = fd.get("peg")
    if peg:
        if peg < 0.5: score += 15; flags.append("PEG<0.5🔥")
        elif peg < 1: score += 12; flags.append("PEG<1✓")
        elif peg < 1.5: score += 6; flags.append("PEG<1.5")
        else: flags.append("PEG High!")
    
    roe = fd.get("roe")
    if roe:
        if roe >= 25: score += 12; flags.append(f"ROE{roe:.0f}%🔥")
        elif roe >= 15: score += 8; flags.append(f"ROE{roe:.0f}%✓")
        elif roe >= 10: score += 4; flags.append(f"ROE{roe:.0f}%")
        else: flags.append(f"ROE Low({roe:.0f}%)")
    
    roce = fd.get("roce")
    if roce:
        if roce >= 25: score += 10; flags.append(f"ROCE{roce:.0f}%🔥")
        elif roce >= 15: score += 7; flags.append(f"ROCE{roce:.0f}%✓")
        elif roce >= 10: score += 3
    
    epsg = fd.get("eps_growth")
    if epsg:
        if epsg >= 30: score += 12; flags.append(f"EPS+{epsg:.0f}%🔥")
        elif epsg >= 15: score += 8; flags.append(f"EPS+{epsg:.0f}%✓")
        elif epsg >= 10: score += 4; flags.append(f"EPS+{epsg:.0f}%")
        else: flags.append(f"EPS Low({epsg:.0f}%)")
    
    revg = fd.get("revenue_growth")
    if revg:
        if revg >= 25: score += 10; flags.append(f"Rev+{revg:.0f}%🔥")
        elif revg >= 15: score += 7; flags.append(f"Rev+{revg:.0f}%✓")
        elif revg >= 10: score += 3
    
    nm = fd.get("net_margin")
    if nm:
        if nm >= 20: score += 8; flags.append(f"Margin{nm:.0f}%🔥")
        elif nm >= 10: score += 5; flags.append(f"Margin{nm:.0f}%✓")
        elif nm >= 5: score += 2
    
    return score, flags

# ═══════════════════════════════════════════════════════════════════════════
#  SCAN FUNCTION
# ═══════════════════════════════════════════════════════════════════════════
def scan_symbol(symbol, progress_callback=None):
    try:
        ticker = yf.Ticker(f"{symbol}.NS")
        df = ticker.history(period=PERIOD, auto_adjust=True)
        
        if df is None or len(df) < MIN_BASE_DAYS:
            return None
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        df = df.dropna(subset=["Close", "Volume"])
        if len(df) < MIN_BASE_DAYS:
            return None
        
        close = df["Close"]
        volume = df["Volume"]
        high = df["High"]
        low = df["Low"]
        
        current_price = float(close.iloc[-1])
        high_52w = float(high.iloc[-252:].max()) if len(high) >= 252 else float(high.max())
        
        base = detect_flat_base(df)
        if not base["has_base"]:
            return None
        if base["base_days"] < MIN_BASE_DAYS or base["vol_spikes"] < MIN_VOL_SPIKES:
            return None
        
        box_top = base["box_top"]
        box_bottom = base["box_bottom"]
        
        rsi = compute_rsi(close)
        ema9 = compute_ema(close, 9)
        ema21 = compute_ema(close, 21)
        ema50 = compute_ema(close, 50)
        ema200 = compute_ema(close, 200)
        adx = compute_adx(high, low, close)
        
        cur_rsi = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0
        cur_ema9 = float(ema9.iloc[-1]) if not pd.isna(ema9.iloc[-1]) else current_price
        cur_ema21 = float(ema21.iloc[-1]) if not pd.isna(ema21.iloc[-1]) else current_price
        cur_ema50 = float(ema50.iloc[-1]) if not pd.isna(ema50.iloc[-1]) else current_price
        cur_ema200 = float(ema200.iloc[-1]) if not pd.isna(ema200.iloc[-1]) else current_price
        cur_adx = float(adx.iloc[-1]) if not pd.isna(adx.iloc[-1]) else 0.0
        
        avg_vol_20 = float(volume.iloc[-20:].mean()) if len(volume) >= 20 else float(volume.mean())
        cur_vol = float(volume.iloc[-1])
        vol_ratio = round(cur_vol / avg_vol_20, 2) if avg_vol_20 > 0 else 0.0
        
        breakout_confirmed, days_since_breakout, breakout_vol_ratio = detect_breakout(df, box_top, avg_vol_20)
        
        stage = classify_trade_stage(current_price, box_top, box_bottom, breakout_confirmed, days_since_breakout)
        setup = calculate_trade_setup(current_price, box_top, box_bottom, high_52w, stage)
        
        if setup["rr_ratio"] and setup["rr_ratio"] < MIN_RR_RATIO:
            return None
        
        sm = check_smart_money(df)
        
        # Technical score
        tech_score = 0
        tech_flags = []
        
        above_ema200 = current_price > cur_ema200
        above_ema50 = current_price > cur_ema50
        above_ema21 = current_price > cur_ema21
        
        if above_ema200: tech_score += 10; tech_flags.append("EMA200✓")
        if above_ema50: tech_score += 8; tech_flags.append("EMA50✓")
        if above_ema21: tech_score += 5; tech_flags.append("EMA21✓")
        
        if 40 <= cur_rsi <= 65: tech_score += 12; tech_flags.append(f"RSI{cur_rsi:.0f}✓")
        elif cur_rsi < 40: tech_score += 5; tech_flags.append(f"RSI{cur_rsi:.0f} Oversold")
        elif cur_rsi > 70: tech_flags.append(f"RSI{cur_rsi:.0f} OB!")
        else: tech_score += 8; tech_flags.append(f"RSI{cur_rsi:.0f}")
        
        if breakout_confirmed:
            tech_score += 20
            tech_flags.append(f"BREAKOUT({days_since_breakout}d ago,{breakout_vol_ratio}x vol)🚀")
        elif current_price >= box_top * (1 - NEAR_BREAKOUT_PCT/100):
            tech_score += 12; tech_flags.append("Near Breakout⚡")
        
        if cur_adx > 25: tech_score += 8; tech_flags.append(f"ADX{cur_adx:.0f}(Trending)")
        if cur_adx > 40: tech_score += 4; tech_flags.append("ADX Strong")
        if vol_ratio > VOL_SPIKE_MULT: tech_score += 6; tech_flags.append(f"VolSpike{vol_ratio:.1f}x")
        
        tech_score += sm["smart_money_score"]
        if sm["smart_money_score"] >= 4:
            tech_flags.append(sm["smart_money_signal"])
        
        # Fundamentals
        time.sleep(DELAY_SCREENER)
        fd = scrape_screener(symbol)
        if not fd:
            time.sleep(DELAY_YFINANCE)
            fd = {}
        
        fund_score, fund_flags = fundamental_score(fd)
        
        # Fundamental filters
        pe = fd.get("pe")
        peg = fd.get("peg")
        roe = fd.get("roe")
        roce = fd.get("roce")
        epsg = fd.get("eps_growth")
        revg = fd.get("revenue_growth")
        nm = fd.get("net_margin")
        
        if MAX_PE and pe and pe > MAX_PE: return None
        if MAX_PEG and peg and peg > MAX_PEG: return None
        if MIN_ROE and roe and roe < MIN_ROE: return None
        if MIN_ROCE and roce and roce < MIN_ROCE: return None
        if MIN_EPS_GROWTH and epsg and epsg < MIN_EPS_GROWTH: return None
        if MIN_REVENUE_GROWTH and revg and revg < MIN_REVENUE_GROWTH: return None
        if MIN_PROFIT_MARGIN and nm and nm < MIN_PROFIT_MARGIN: return None
        
        total_score = tech_score + fund_score + sm["smart_money_score"]
        if breakout_confirmed and fund_score >= 30:
            total_score += 15
        
        return {
            "Symbol": symbol,
            "Company": fd.get("company_name", symbol),
            "Sector": get_sector(symbol),
            "Scan_Date": datetime.now().strftime("%Y-%m-%d"),
            "Trade_Stage": stage,
            "Entry_Price": setup.get("entry"),
            "Stop_Loss": setup.get("stop_loss"),
            "Target_1": setup.get("target1"),
            "Target_2": setup.get("target2"),
            "RR_Ratio": setup.get("rr_ratio"),
            "Risk_Pct": setup.get("risk_pct"),
            "Upside_Pct": setup.get("upside_pct"),
            "Entry_Type": setup.get("entry_type"),
            "Breakout_Confirmed": breakout_confirmed,
            "Days_Since_Breakout": days_since_breakout if breakout_confirmed else None,
            "Breakout_Vol_Ratio": breakout_vol_ratio if breakout_confirmed else None,
            "OBV_Slope": sm["obv_slope"],
            "OBV_Accumulation": sm["obv_accumulation"],
            "Up_Vol_vs_Down_Vol": sm["up_vol_vs_down_vol"],
            "Smart_Money_Signal": sm["smart_money_signal"],
            "Smart_Money_Score": sm["smart_money_score"],
            "CMP": round(current_price, 2),
            "52W_High": round(high_52w, 2),
            "Box_Top": base["box_top"],
            "Box_Bottom": base["box_bottom"],
            "Base_Width_Pct": base["base_width_pct"],
            "Base_Days": base["base_days"],
            "Fall_From_Peak": base["fall_from_peak_pct"],
            "Vol_Spikes": base["vol_spikes"],
            "RSI": round(cur_rsi, 1),
            "EMA21": round(cur_ema21, 2),
            "EMA50": round(cur_ema50, 2),
            "EMA200": round(cur_ema200, 2),
            "ADX": round(cur_adx, 1),
            "Vol_Ratio": vol_ratio,
            "Tech_Flags": " | ".join(tech_flags),
            "Tech_Score": tech_score,
            "PE": pe,
            "PEG": peg,
            "ROE": roe,
            "ROCE": roce,
            "EPS_Growth": epsg,
            "Rev_Growth": revg,
            "Net_Margin": nm,
            "Fund_Flags": " | ".join(fund_flags),
            "Fund_Score": fund_score,
            "Total_Score": total_score,
        }
    except:
        return None

# ═══════════════════════════════════════════════════════════════════════════
#  STREAMLIT UI
# ═══════════════════════════════════════════════════════════════════════════
def main():
    st.markdown('<div class="main-header">📈 NSE Master Scanner V2</div>', unsafe_allow_html=True)
    st.markdown("*Full Nifty 500 · Flat Base · Breakout Detection · Smart Money · Risk/Reward*")
    
    # ─── Sidebar ──────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("## ⚙️ Scan Settings")
        
        scan_limit = st.number_input("Stocks to Scan", min_value=10, max_value=500, value=100, step=10,
                                     help="Higher = slower but more comprehensive")
        
        min_base_days = st.slider("Min Base Days", 60, 240, 120, 20,
                                  help="Minimum consolidation period")
        
        max_base_width = st.slider("Max Base Width %", 15, 50, 35, 5,
                                   help="Maximum price range within base")
        
        near_breakout = st.slider("Near Breakout %", 3, 15, 8, 1,
                                  help="How close to box top for pre-breakout")
        
        min_rr = st.slider("Min R:R Ratio", 1.0, 3.0, 1.5, 0.5,
                          help="Minimum Risk:Reward ratio")
        
        st.markdown("---")
        st.markdown("## 🎯 Filter Presets")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("⚡ Aggressive", use_container_width=True):
                st.session_state.scan_limit = 200
                st.session_state.min_base_days = 90
                st.session_state.max_base_width = 40
                st.session_state.near_breakout = 10
                st.session_state.min_rr = 1.2
                st.rerun()
        with col2:
            if st.button("🛡️ Conservative", use_container_width=True):
                st.session_state.scan_limit = 100
                st.session_state.min_base_days = 150
                st.session_state.max_base_width = 25
                st.session_state.near_breakout = 5
                st.session_state.min_rr = 2.0
                st.rerun()
        
        st.markdown("---")
        st.markdown("## 📊 Market Context")
        
        market = get_market_context()
        status_color = "🟢" if market["status"] == "BULLISH" else "🟡" if market["status"] == "NEUTRAL" else "🔴"
        st.markdown(f"**Nifty 50:** ₹{market.get('nifty', 'N/A')}")
        st.markdown(f"**Status:** {status_color} {market.get('status', 'Unknown')}")
        st.markdown(f"**Trend:** {market.get('trend', 'Unknown')}")
        st.markdown(f"**VIX (approx):** {market.get('vix', 'N/A')}")
        
        condition = market.get("trading_condition", "UNKNOWN")
        if condition == "FAVORABLE":
            st.success("✅ Trading conditions favorable")
        elif condition == "CAUTIOUS":
            st.warning("⚠️ Be cautious - mixed signals")
        else:
            st.error("❌ Avoid new positions")
        
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
    
    # ─── Main Area ──────────────────────────────────────────────────────
    
    # Market Context Banner
    market = get_market_context()
    if market.get("trading_condition") == "FAVORABLE":
        st.success(f"📊 {market.get('message', '')} | VIX: {market.get('vix', 0)}")
    elif market.get("trading_condition") == "CAUTIOUS":
        st.warning(f"📊 {market.get('message', '')} | VIX: {market.get('vix', 0)}")
    else:
        st.error(f"📊 {market.get('message', '')} | VIX: {market.get('vix', 0)}")
    
    # Scan button
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        if st.button("🚀 RUN SCAN", use_container_width=True):
            st.session_state.run_scan = True
    
    with col2:
        if st.button("📥 Export CSV", use_container_width=True):
            if "scan_results" in st.session_state and st.session_state.scan_results is not None:
                df = st.session_state.scan_results
                csv = df.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"nse_scan_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
    
    with col3:
        if st.button("📋 Alerts Only", use_container_width=True):
            st.session_state.show_alerts_only = not st.session_state.get("show_alerts_only", False)
    
    # ─── Run Scan ──────────────────────────────────────────────────────
    if "run_scan" not in st.session_state:
        st.session_state.run_scan = False
    
    if st.session_state.run_scan:
        with st.spinner("Scanning stocks... This may take a few minutes"):
            symbols = get_nifty500_symbols()
            if scan_limit:
                symbols = symbols[:scan_limit]
            
            st.info(f"Scanning {len(symbols)} symbols...")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            results = []
            for i, sym in enumerate(symbols):
                status_text.text(f"Scanning: {sym} ({i+1}/{len(symbols)})")
                progress_bar.progress((i+1)/len(symbols))
                
                r = scan_symbol(sym)
                if r:
                    results.append(r)
                time.sleep(DELAY_YFINANCE)
            
            progress_bar.empty()
            status_text.empty()
            
            if results:
                df = pd.DataFrame(results)
                
                # Assign priority
                def assign_priority(row):
                    stage = str(row.get("Trade_Stage", ""))
                    score = row.get("Total_Score", 0) or 0
                    rr = row.get("RR_Ratio", 0) or 0
                    
                    if "BREAKOUT" in stage and "PRE" not in stage and "EXTENDED" not in stage:
                        if score >= 70 and rr >= 2.0:
                            return "P1 🔥 ACT NOW"
                        elif score >= 50:
                            return "P1 ⭐ ACT NOW"
                        else:
                            return "P2 ✓ HIGH ALERT"
                    elif "PRE-BREAKOUT" in stage:
                        if score >= 60:
                            return "P2 ⚡ SET ALERT"
                        else:
                            return "P2 SET ALERT"
                    elif "ACCUMULATION" in stage:
                        if score >= 70:
                            return "P3 🐋 WATCHLIST"
                        else:
                            return "P3 WATCHLIST"
                    elif "EXTENDED" in stage:
                        return "P4 | AVOID NEW ENTRY"
                    else:
                        return "P4 | MONITOR"
                
                df["Priority"] = df.apply(assign_priority, axis=1)
                
                # Sort
                priority_order = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
                df["_psort"] = df["Priority"].str[:2].map(priority_order).fillna(5)
                df = df.sort_values(["_psort", "Total_Score"], ascending=[True, False]).drop("_psort", axis=1)
                
                st.session_state.scan_results = df
                st.session_state.run_scan = False
                st.rerun()
            else:
                st.warning("No stocks qualified. Try adjusting filters.")
                st.session_state.run_scan = False
    
    # ─── Display Results ──────────────────────────────────────────────
    if "scan_results" in st.session_state and st.session_state.scan_results is not None:
        df = st.session_state.scan_results
        
        # Summary metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Total Qualified", len(df))
        with col2:
            p1 = len(df[df["Priority"].str.startswith("P1")])
            st.metric("🔥 P1 - Act Now", p1, delta_color="off")
        with col3:
            p2 = len(df[df["Priority"].str.startswith("P2")])
            st.metric("⚡ P2 - Alerts", p2, delta_color="off")
        with col4:
            p3 = len(df[df["Priority"].str.startswith("P3")])
            st.metric("📋 P3 - Watchlist", p3, delta_color="off")
        with col5:
            avg_score = round(df["Total_Score"].mean(), 1) if not df.empty else 0
            st.metric("Avg Score", avg_score)
        
        # Filter toggle
        if st.session_state.get("show_alerts_only", False):
            df = df[df["Priority"].str.startswith(("P1", "P2"))]
            st.info(f"Showing only P1 and P2 alerts ({len(df)} stocks)")
        
        st.markdown("---")
        
        # ─── P1 Cards ──────────────────────────────────────────────────
        p1_df = df[df["Priority"].str.startswith("P1")]
        if not p1_df.empty:
            st.markdown("## 🔥 P1 — ACT NOW")
            for _, row in p1_df.iterrows():
                with st.container():
                    st.markdown(f"""
                    <div class="p1-card">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <h3 style="margin:0;">{row['Symbol']} <span style="font-size:0.8rem;font-weight:400;">{row.get('Company', '')}</span></h3>
                                <span style="font-size:0.8rem;">{row.get('Sector', '')} · {row.get('Trade_Stage', '')}</span>
                            </div>
                            <div style="text-align:right;">
                                <span style="font-size:1.2rem;font-weight:700;">₹{row['CMP']:.2f}</span>
                                <br>
                                <span style="font-size:0.8rem;">Score: {row['Total_Score']:.0f}</span>
                            </div>
                        </div>
                        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-top: 0.8rem; font-size:0.9rem;">
                            <div><strong>Entry:</strong> ₹{row['Entry_Price']:.2f} {row.get('Entry_Type', '')}</div>
                            <div><strong>SL:</strong> ₹{row['Stop_Loss']:.2f}</div>
                            <div><strong>Target 1:</strong> ₹{row['Target_1']:.2f}</div>
                            <div><strong>R:R:</strong> {row['RR_Ratio']:.2f}x</div>
                        </div>
                        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-top: 0.5rem; font-size:0.8rem;">
                            <div><strong>Smart Money:</strong> {row.get('Smart_Money_Signal', 'N/A')}</div>
                            <div><strong>Breakout:</strong> {row.get('Days_Since_Breakout', 'N/A')} days ago</div>
                            <div><strong>Vol Ratio:</strong> {row.get('Breakout_Vol_Ratio', 'N/A')}x</div>
                        </div>
                        <div style="margin-top:0.5rem; font-size:0.8rem; color: #a0a0b0;">
                            {row.get('Tech_Flags', '')} | {row.get('Fund_Flags', '')}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.markdown("---")
        
        # ─── P2 Cards ──────────────────────────────────────────────────
        p2_df = df[df["Priority"].str.startswith("P2")]
        if not p2_df.empty:
            st.markdown("## ⚡ P2 — SET ALERTS")
            cols = st.columns(2)
            for idx, (_, row) in enumerate(p2_df.iterrows()):
                with cols[idx % 2]:
                    st.markdown(f"""
                    <div class="p2-card">
                        <div style="display:flex; justify-content:space-between;">
                            <span><strong>{row['Symbol']}</strong> <span style="font-size:0.8rem;">{row.get('Sector', '')}</span></span>
                            <span>₹{row['CMP']:.2f}</span>
                        </div>
                        <div style="font-size:0.85rem; margin-top:0.3rem;">
                            <span>Entry: ₹{row['Entry_Price']:.2f} | SL: ₹{row['Stop_Loss']:.2f}</span>
                            <br>
                            <span>R:R {row['RR_Ratio']:.2f}x | Score: {row['Total_Score']:.0f}</span>
                            <br>
                            <span style="font-size:0.75rem;">{row.get('Smart_Money_Signal', '')}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.markdown("---")
        
        # ─── P3 Cards ──────────────────────────────────────────────────
        p3_df = df[df["Priority"].str.startswith("P3")]
        if not p3_df.empty:
            st.markdown("## 📋 P3 — WATCHLIST")
            cols = st.columns(3)
            for idx, (_, row) in enumerate(p3_df.iterrows()):
                with cols[idx % 3]:
                    st.markdown(f"""
                    <div class="p3-card">
                        <div style="display:flex; justify-content:space-between;">
                            <span><strong>{row['Symbol']}</strong></span>
                            <span>₹{row['CMP']:.2f}</span>
                        </div>
                        <div style="font-size:0.8rem;">
                            Base: {row['Base_Days']}d | Box: ₹{row['Box_Top']:.2f}
                            <br>
                            Score: {row['Total_Score']:.0f} | R:R {row['RR_Ratio']:.2f}x
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.markdown("---")
        
        # ─── P4 Summary ───────────────────────────────────────────────
        p4_df = df[df["Priority"].str.startswith("P4")]
        if not p4_df.empty:
            with st.expander(f"📌 P4 — Monitor/Avoid ({len(p4_df)} stocks)"):
                st.write(", ".join(p4_df["Symbol"].tolist()))
        
        # ─── Full Data Table ──────────────────────────────────────────
        with st.expander("📊 Full Results Table"):
            display_cols = ["Priority", "Symbol", "Sector", "CMP", "Trade_Stage", 
                           "Entry_Price", "Stop_Loss", "Target_1", "RR_Ratio",
                           "Smart_Money_Signal", "Total_Score"]
            display_df = df[[c for c in display_cols if c in df.columns]].copy()
            
            # Format floats
            for col in ["CMP", "Entry_Price", "Stop_Loss", "Target_1", "RR_Ratio", "Total_Score"]:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "-")
            
            st.dataframe(display_df, use_container_width=True, height=400)
    
    else:
        st.info("👈 Configure settings and click 'RUN SCAN' to start")

if __name__ == "__main__":
    main()