
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime

# 페이지 설정
st.set_page_config(
    page_title="주식 1년 주가 분석",
    page_icon="📈",
    layout="wide"
)

# 대표 종목명 → 티커 매핑
STOCKS = {
    "삼성전자": "005930.KS",
    "삼성전자우": "005935.KS",
    "sk하이닉스": "000660.KS",
    "현대차": "005380.KS",
    "네이버": "035420.KS",
    "카카오": "035720.KS",
    "lg에너지솔루션": "373220.KS",
    "애플": "AAPL",
    "apple": "AAPL",
    "테슬라": "TSLA",
    "tesla": "TSLA",
    "엔비디아": "NVDA",
    "nvidia": "NVDA",
    "마이크로소프트": "MSFT",
    "microsoft": "MSFT",
    "구글": "GOOGL",
    "google": "GOOGL",
    "아마존": "AMZN",
    "amazon": "AMZN",
}


def get_ticker(stock_name):
    """종목명 또는 티커를 입력받아 티커를 반환합니다."""
    stock_name = stock_name.strip()

    # 대표 종목 사전에서 검색
    ticker = STOCKS.get(stock_name.lower())
    if ticker:
        return ticker

    # 티커 형식으로 입력한 경우 그대로 사용
    if "." in stock_name or stock_name.isupper():
        return stock_name.upper()

    # yfinance 검색 기능으로 종목명 검색
    try:
        search = yf.Search(stock_name, max_results=10)
        quotes = search.quotes

        if quotes:
            # 주식 또는 ETF 검색 결과 우선
            for quote in quotes:
                if quote.get("quoteType") in ["EQUITY", "ETF"]:
                    return quote.get("symbol")

            # 검색 결과가 있으면 첫 번째 티커 사용
            return quotes[0].get("symbol")

    except Exception:
        pass

    return stock_name.upper()


# 제목
st.title("📈 주식 1년 주가 분석")
st.write("종목명을 입력하고 버튼을 클릭하면 최근 1년간의 주가를 확인할 수 있습니다.")

# 입력 영역
with st.form("stock_form"):
    stock_input = st.text_input(
        "주식 종목명 또는 티커",
        placeholder="예: 삼성전자, 애플, AAPL, 005930.KS"
    )

    submitted = st.form_submit_button(
        "주가 조회하기",
        use_container_width=True
    )


if submitted:
    if not stock_input.strip():
        st.warning("종목명 또는 티커를 입력해 주세요.")

    else:
        ticker = get_ticker(stock_input)

        with st.spinner(f"{ticker} 주가 데이터를 불러오는 중입니다..."):
            try:
                # 최근 1년 주가 데이터 조회
                stock = yf.Ticker(ticker)
                data = stock.history(period="1y", auto_adjust=True)

                if data.empty:
                    st.error(
                        "주가 데이터를 찾을 수 없습니다. "
                        "종목명이나 티커를 확인해 주세요."
                    )

                else:
                    # 종목 정보
                    info = stock.info
                    company_name = info.get("longName", ticker)
                    currency = info.get("currency", "")

                    st.subheader(f"{company_name} ({ticker})")

                    # 주요 지표
                    first_price = data["Close"].iloc[0]
                    last_price = data["Close"].iloc[-1]

                    change = last_price - first_price
                    change_percent = (change / first_price) * 100

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "최근 종가",
                        f"{last_price:,.2f} {currency}"
                    )

                    col2.metric(
                        "1년 변동액",
                        f"{change:,.2f} {currency}",
                        delta=f"{change_percent:.2f}%"
                    )

                    col3.metric(
                        "조회 기간",
                        f"{data.index[0].strftime('%Y-%m-%d')} ~ "
                        f"{data.index[-1].strftime('%Y-%m-%d')}"
                    )

                    # Plotly 선그래프
                    fig = go.Figure()

                    fig.add_trace(
                        go.Scatter(
                            x=data.index,
                            y=data["Close"],
                            mode="lines",
                            name="종가",
                            line=dict(width=2),
                            hovertemplate=(
                                "날짜: %{x|%Y-%m-%d}<br>"
                                "종가: %{y:,.2f}<extra></extra>"
                            )
                        )
                    )

                    fig.update_layout(
                        title=f"{company_name} 최근 1년 주가",
                        xaxis_title="날짜",
                        yaxis_title=f"주가 ({currency})",
                        template="plotly_white",
                        hovermode="x unified",
                        height=550,
                        margin=dict(l=20, r=20, t=60, b=20)
                    )

                    fig.update_xaxes(
                        rangeslider_visible=True
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                    # 데이터 테이블
                    with st.expander("주가 데이터 보기"):
                        display_data = data[["Close"]].copy()
                        display_data.columns = ["종가"]
                        display_data.index = display_data.index.strftime(
                            "%Y-%m-%d"
                        )

                        st.dataframe(
                            display_data.sort_index(ascending=False),
                            use_container_width=True
                        )

                        # CSV 다운로드
                        csv = display_data.to_csv().encode("utf-8-sig")

                        st.download_button(
                            label="주가 데이터 CSV 다운로드",
                            data=csv,
                            file_name=f"{ticker}_1year_stock.csv",
                            mime="text/csv"
                        )

            except Exception as e:
                st.error(f"주가 조회 중 오류가 발생했습니다: {e}")

st.caption(
    "※ 주가 데이터는 Yahoo Finance에서 제공하며, "
    "실시간 데이터가 아닐 수 있습니다."
)
