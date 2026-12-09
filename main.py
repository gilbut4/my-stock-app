
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import pandas as pd


# --------------------------------------------------
# 페이지 설정
# --------------------------------------------------
st.set_page_config(
    page_title="주식 분석 및 모의 투자",
    page_icon="📈",
    layout="wide"
)


# --------------------------------------------------
# 종목명 → 티커 변환
# --------------------------------------------------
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
    """종목명 또는 티커를 티커 코드로 변환합니다."""
    stock_name = stock_name.strip()

    ticker = STOCKS.get(stock_name.lower())

    if ticker:
        return ticker

    # 티커를 직접 입력한 경우
    if "." in stock_name or stock_name.isupper():
        return stock_name.upper()

    # Yahoo Finance에서 종목명 검색
    try:
        search = yf.Search(stock_name, max_results=10)
        quotes = search.quotes

        if quotes:
            for quote in quotes:
                if quote.get("quoteType") in ["EQUITY", "ETF"]:
                    return quote.get("symbol")

            return quotes[0].get("symbol")

    except Exception:
        pass

    return stock_name.upper()


# --------------------------------------------------
# 주가 데이터 조회
# --------------------------------------------------
@st.cache_data(ttl=300)
def get_stock_data(ticker):
    """최근 1년 주가 데이터를 가져옵니다."""
    stock = yf.Ticker(ticker)

    data = stock.history(
        period="1y",
        auto_adjust=True
    )

    if data.empty:
        return None, None

    info = stock.info

    company_name = info.get("longName", ticker)
    currency = info.get("currency", "USD")

    return data, {
        "company_name": company_name,
        "currency": currency
    }


# --------------------------------------------------
# 환율 데이터 조회
# --------------------------------------------------
@st.cache_data(ttl=300)
def get_usd_krw_data():
    """최근 1년 USD/KRW 환율 데이터를 가져옵니다."""
    fx = yf.Ticker("KRW=X")

    data = fx.history(
        period="1y",
        auto_adjust=True
    )

    if data.empty:
        return None

    return data["Close"]


def get_nearest_price(series, date):
    """특정 날짜와 가장 가까운 데이터 값을 반환합니다."""
    if series is None or series.empty:
        return None

    date = pd.Timestamp(date)

    if date.tzinfo is None and series.index.tz is not None:
        date = date.tz_localize(series.index.tz)
    elif date.tzinfo is not None and series.index.tz is None:
        date = date.tz_localize(None)

    index = series.index

    if index.tz is not None and date.tz is None:
        date = date.tz_localize(index.tz)

    nearest_idx = index.get_indexer(
        [date],
        method="nearest"
    )[0]

    if nearest_idx == -1:
        return None

    return float(series.iloc[nearest_idx])


# --------------------------------------------------
# Plotly 주가 그래프
# --------------------------------------------------
def draw_stock_chart(data, title, currency):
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
        title=title,
        xaxis_title="날짜",
        yaxis_title=f"주가 ({currency})",
        template="plotly_white",
        hovermode="x unified",
        height=500
    )

    fig.update_xaxes(rangeslider_visible=True)

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# --------------------------------------------------
# 앱 제목
# --------------------------------------------------
st.title("📈 주식 분석 및 모의 투자")
st.write("주식의 최근 1년 주가를 확인하고 가상 투자 수익을 계산해 보세요.")

# 메뉴
page = st.radio(
    "페이지 선택",
    ["1년 주가 보기", "모의 투자 시뮬레이션"],
    horizontal=True
)

st.divider()


# ==================================================
# 페이지 1: 1년 주가 보기
# ==================================================
if page == "1년 주가 보기":

    st.header("📊 최근 1년 주가")

    with st.form("stock_chart_form"):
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

            with st.spinner("주가 데이터를 불러오는 중입니다..."):

                try:
                    data, info = get_stock_data(ticker)

                    if data is None:
                        st.error("주가 데이터를 찾을 수 없습니다.")

                    else:
                        company_name = info["company_name"]
                        currency = info["currency"]

                        st.subheader(
                            f"{company_name} ({ticker})"
                        )

                        first_price = float(data["Close"].iloc[0])
                        last_price = float(data["Close"].iloc[-1])

                        change = last_price - first_price
                        change_percent = (
                            change / first_price
                        ) * 100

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

                        draw_stock_chart(
                            data,
                            f"{company_name} 최근 1년 주가",
                            currency
                        )

                        with st.expander("주가 데이터 보기"):

                            display_data = data[["Close"]].copy()
                            display_data.columns = ["종가"]

                            display_data.index = (
                                display_data.index.strftime("%Y-%m-%d")
                            )

                            st.dataframe(
                                display_data.sort_index(
                                    ascending=False
                                ),
                                use_container_width=True
                            )

                            csv = display_data.to_csv().encode(
                                "utf-8-sig"
                            )

                            st.download_button(
                                "CSV 다운로드",
                                data=csv,
                                file_name=f"{ticker}_1year.csv",
                                mime="text/csv"
                            )

                except Exception as e:
                    st.error(f"오류가 발생했습니다: {e}")


# ==================================================
# 페이지 2: 모의 투자 시뮬레이션
# ==================================================
elif page == "모의 투자 시뮬레이션":

    st.header("💰 모의 투자 시뮬레이션")

    st.write(
        "1년 전에 투자했다고 가정하고 현재 평가 금액과 수익률을 계산합니다."
    )

    with st.form("simulation_form"):

        stock_input = st.text_input(
            "투자할 주식 종목명 또는 티커",
            placeholder="예: 삼성전자, 애플, AAPL"
        )

        investment_amount = st.number_input(
            "투자 금액 (원)",
            min_value=1000,
            max_value=1000000000,
            value=1000000,
            step=100000,
            format="%d"
        )

        submitted = st.form_submit_button(
            "모의 투자 시작하기",
            use_container_width=True
        )

    if submitted:

        if not stock_input.strip():
            st.warning("종목명을 입력해 주세요.")

        elif investment_amount <= 0:
            st.warning("투자 금액은 0보다 커야 합니다.")

        else:

            ticker = get_ticker(stock_input)

            with st.spinner("투자 시뮬레이션을 계산하는 중입니다..."):

                try:
                    data, info = get_stock_data(ticker)

                    if data is None:
                        st.error(
                            "주가 데이터를 찾을 수 없습니다. "
                            "종목명이나 티커를 확인해 주세요."
                        )

                    else:

                        company_name = info["company_name"]
                        currency = info["currency"]

                        # 첫 거래일과 최근 거래일 종가
                        start_date = data.index[0]
                        end_date = data.index[-1]

                        start_price = float(
                            data["Close"].iloc[0]
                        )

                        current_price = float(
                            data["Close"].iloc[-1]
                        )

                        # 한국 주식인지 확인
                        is_korean_stock = ticker.endswith(
                            (".KS", ".KQ")
                        )

                        # ----------------------------------
                        # 한국 주식: 원화 그대로 계산
                        # ----------------------------------
                        if is_korean_stock:

                            invested_amount = float(
                                investment_amount
                            )

                            shares = (
                                invested_amount / start_price
                            )

                            current_value = (
                                shares * current_price
                            )

                        # ----------------------------------
                        # 미국 주식: 환율 반영
                        # ----------------------------------
                        else:

                            fx_data = get_usd_krw_data()

                            if fx_data is None:
                                st.error(
                                    "환율 데이터를 가져올 수 없습니다."
                                )
                                st.stop()

                            start_fx = get_nearest_price(
                                fx_data,
                                start_date
                            )

                            current_fx = get_nearest_price(
                                fx_data,
                                end_date
                            )

                            if (
                                start_fx is None
                                or current_fx is None
                            ):
                                st.error(
                                    "환율 데이터를 계산할 수 없습니다."
                                )
                                st.stop()

                            # 투자 당시 원화를 달러로 환전
                            invested_usd = (
                                investment_amount / start_fx
                            )

                            # 매수 가능한 주식 수
                            shares = (
                                invested_usd / start_price
                            )

                            # 현재 주식 평가액(USD)
                            current_value_usd = (
                                shares * current_price
                            )

                            # 현재 환율로 원화 환산
                            current_value = (
                                current_value_usd * current_fx
                            )

                            invested_amount = float(
                                investment_amount
                            )

                        # ----------------------------------
                        # 수익 계산
                        # ----------------------------------
                        profit = (
                            current_value - invested_amount
                        )

                        profit_percent = (
                            profit / invested_amount
                        ) * 100

                        # ----------------------------------
                        # 결과 표시
                        # ----------------------------------
                        st.subheader(
                            f"{company_name} ({ticker})"
                        )

                        st.caption(
                            f"투자 시점: "
                            f"{start_date.strftime('%Y-%m-%d')} | "
                            f"평가 시점: "
                            f"{end_date.strftime('%Y-%m-%d')}"
                        )

                        col1, col2, col3 = st.columns(3)

                        col1.metric(
                            "초기 투자금",
                            f"{investment_amount:,.0f}원"
                        )

                        col2.metric(
                            "현재 평가금",
                            f"{current_value:,.0f}원",
                            delta=f"{profit:,.0f}원"
                        )

                        col3.metric(
                            "총 수익률",
                            f"{profit_percent:.2f}%"
                        )

                        # ----------------------------------
                        # 수익 안내
                        # ----------------------------------
                        if profit > 0:
                            st.success(
                                f"🎉 모의 투자 결과 "
                                f"{profit:,.0f}원의 수익이 발생했습니다!"
                            )

                        elif profit < 0:
                            st.error(
                                f"📉 모의 투자 결과 "
                                f"{abs(profit):,.0f}원의 손실이 발생했습니다."
                            )

                        else:
                            st.info(
                                "투자금과 현재 평가금이 같습니다."
                            )

                        # ----------------------------------
                        # 원화 기준 평가금 그래프
                        # ----------------------------------
                        chart_data = data.copy()

                        if is_korean_stock:
                            chart_data["Value_KRW"] = (
                                chart_data["Close"]
                                / start_price
                                * investment_amount
                            )

                        else:
                            fx_data = get_usd_krw_data()

                            # 주가 날짜와 환율 날짜를 맞춤
                            fx_aligned = fx_data.reindex(
                                chart_data.index,
                                method="nearest"
                            )

                            # 초기 투자금 대비 원화 평가금
                            chart_data["Value_KRW"] = (
                                chart_data["Close"]
                                / start_price
                                * investment_amount
                                * fx_aligned
                                / start_fx
                            )

                        fig = go.Figure()

                        fig.add_trace(
                            go.Scatter(
                                x=chart_data.index,
                                y=chart_data["Value_KRW"],
                                mode="lines",
                                name="투자 평가금",
                                line=dict(width=3),
                                hovertemplate=(
                                    "날짜: %{x|%Y-%m-%d}<br>"
                                    "평가금: %{y:,.0f}원"
                                    "<extra></extra>"
                                )
                            )
                        )

                        # 초기 투자금 기준선
                        fig.add_hline(
                            y=investment_amount,
                            line_dash="dash",
                            annotation_text="초기 투자금"
                        )

                        fig.update_layout(
                            title=(
                                f"{company_name} "
                                "1년 모의 투자 평가금 변화"
                            ),
                            xaxis_title="날짜",
                            yaxis_title="평가금 (원)",
                            template="plotly_white",
                            hovermode="x unified",
                            height=550
                        )

                        fig.update_xaxes(
                            rangeslider_visible=True
                        )

                        st.plotly_chart(
                            fig,
                            use_container_width=True
                        )

                        # ----------------------------------
                        # 투자 정보
                        # ----------------------------------
                        with st.expander("투자 계산 상세 정보"):

                            st.write(
                                f"매수 당시 주가: "
                                f"{start_price:,.2f} {currency}"
                            )

                            st.write(
                                f"최근 주가: "
                                f"{current_price:,.2f} {currency}"
                            )

                            st.write(
                                f"가상 보유 주식 수: "
                                f"{shares:,.4f}주"
                            )

                            st.write(
                                f"초기 투자금: "
                                f"{investment_amount:,.0f}원"
                            )

                            st.write(
                                f"현재 평가금: "
                                f"{current_value:,.0f}원"
                            )

                            st.write(
                                f"수익 또는 손실: "
                                f"{profit:,.0f}원"
                            )

                            st.write(
                                f"수익률: "
                                f"{profit_percent:.2f}%"
                            )

                except Exception as e:
                    st.error(
                        f"시뮬레이션 중 오류가 발생했습니다: {e}"
                    )


# --------------------------------------------------
# 하단 안내
# --------------------------------------------------
st.divider()

st.caption(
    "※ 본 서비스는 Yahoo Finance의 데이터를 활용한 모의 투자입니다. "
    "실제 매매 수수료, 세금, 환전 수수료는 반영하지 않습니다."
)
