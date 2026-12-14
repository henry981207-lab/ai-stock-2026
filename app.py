import streamlit as st
import yfinance as yf
import pandas as pd
from google import genai

# 1. 網頁基本設定
st.set_page_config(page_title="AI 股票趨勢分析小幫手", page_icon="📈", layout="wide")

st.title("📈 AI 股票趨勢分析小幫手")
st.caption("⚠️ 免責聲明：本網站為程式設計與金融科技學習專題，所有數據與 AI 分析僅供參考，不構成任何投資買賣建議。")

# 2. 側邊欄設定
with st.sidebar:
    st.header("⚙️ 系統設定")
    api_key = st.text_input("請輸入 Gemini API Key", type="password", help="可至 Google AI Studio 免費申請")
    period = st.selectbox("選擇歷史資料區間", ["1mo", "3mo", "6mo", "1y"], index=1)
    st.markdown("---")
    st.markdown("💡 **股票代號輸入提示：**")
    st.markdown("- **台股上市**：代號加 `.TW`（如 `2330.TW`）")
    st.markdown("- **台股上櫃**：代號加 `.TWO`（如 `8069.TWO`）")
    st.markdown("- **美股**：直接輸入代號（如 `AAPL`、`NVDA`）")

# 3. 技術指標計算函式
def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df['MA5'] = df['Close'].rolling(window=5).mean()
    df['MA20'] = df['Close'].rolling(window=20).mean()
    
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

# 4. 主畫面輸入區
col_input, col_btn = st.columns([3, 1])
with col_input:
    symbol = st.text_input("請輸入欲分析的股票代號：", value="2330.TW").strip().upper()
with col_btn:
    st.write("")
    st.write("")
    analyze_clicked = st.button("🚀 開始 AI 分析", use_container_width=True)

# 5. 執行分析流程
if analyze_clicked:
    if not api_key:
        st.error("❌ 請先在左側邊欄輸入你的 Gemini API Key！")
    elif not symbol:
        st.error("❌ 請輸入股票代號！")
    else:
        try:
            with st.spinner(f"正在抓取 {symbol} 的市場數據並進行運算..."):
                ticker = yf.Ticker(symbol)
                df = ticker.history(period=period)

            if df.empty or len(df) < 20:
                st.warning(f"⚠️ 找不到 `{symbol}` 的足夠歷史資料，請確認代號是否正確（台股請記得加上 `.TW` 或 `.TWO`）。")
            else:
                df = calculate_indicators(df)
                latest = df.iloc[-1]
                prev = df.iloc[-2]
                
                price_change = latest['Close'] - prev['Close']
                pct_change = (price_change / prev['Close']) * 100

                st.subheader(f"📊 {symbol} 最新市場數據")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("最新收盤價", f"{latest['Close']:.2f}", f"{price_change:+.2f} ({pct_change:+.2f}%)")
                m2.metric("5日均線 (MA5)", f"{latest['MA5']:.2f}")
                m3.metric("20日均線 (MA20)", f"{latest['MA20']:.2f}")
                m4.metric("14日 RSI 指標", f"{latest['RSI']:.2f}")

                st.subheader("📉 股價與均線走勢圖")
                chart_data = df[['Close', 'MA5', 'MA20']].rename(columns={
                    'Close': '收盤價',
                    'MA5': '5日均線',
                    'MA20': '20日均線'
                })
                st.line_chart(chart_data)

                summary_text = f"""
                股票代號: {symbol}
                資料區間: {period}
                最新收盤價: {latest['Close']:.2f} (單日漲跌幅: {pct_change:+.2f}%)
                5日均線 (MA5): {latest['MA5']:.2f}
                20日均線 (MA20): {latest['MA20']:.2f}
                14日 RSI 指標: {latest['RSI']:.2f}
                區間最高價: {df['High'].max():.2f}
                區間最低價: {df['Low'].min():.2f}
                """

                with st.spinner("🤖 AI 正在解讀技術指標並撰寫報告..."):
                    client = genai.Client(api_key=api_key)
                    prompt = f"""
                    你是一位擅長用白話文教學的金融分析師。請根據以下計算好的股票技術數據，為高中生與投資初學者寫一份結構清晰的技術面分析報告。
                    
                    【分析數據】
                    {summary_text}
                    
                    【輸出格式要求】
                    請使用繁體中文，分為以下三個部分條列說明（總字數約 250~350 字）：
                    1. **目前趨勢判讀**：比較收盤價、MA5 與 MA20 的高低位置，說明目前偏多頭、空頭還是盤整。
                    2. **市場熱度（RSI 解讀）**：根據 RSI 數值（通常大於 70 為過熱、小於 30 為過冷），說明目前買賣力道。
                    3. **後續觀察重點**：列出 2 個接下來值得留意的關鍵價位或訊號。
                    """
                    
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )

                st.subheader("🤖 Gemini AI 深度分析報告")
                st.info(response.text)

        except Exception as e:
            st.error(f"執行過程中發生錯誤，請檢查網路連線或 API Key 是否正確。\n\n詳細錯誤訊息：`{e}`")