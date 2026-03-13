import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.title("Multi-Stock Intrinsic Value Dashboard with Watchlist Table")

# --- User Inputs ---
tickers_input = st.text_input("Enter tickers separated by commas", "SOFI,AAPL,NVDA")
pe_ratio = st.slider("Fair PE Multiple", 10, 50, 25)

tickers = [t.strip().upper() for t in tickers_input.split(",")]

# --- Prepare Watchlist Summary ---
summary = []

for ticker in tickers:
    try:
        stock = yf.Ticker(ticker)
        price = stock.history(period="2y")["Close"]
        current_price = price[-1]
        
        # Earnings
        earnings = stock.quarterly_earnings
        earnings.index = pd.to_datetime(earnings.index)
        earnings["TTM_EPS"] = earnings["Earnings"].rolling(4).sum()
        
        # Forward EPS projection
        fwd_growth = stock.info.get("earningsQuarterlyGrowth", None)
        if fwd_growth:
            last_eps = earnings["TTM_EPS"].iloc[-1]
            proj_eps = [last_eps * ((1 + fwd_growth) ** (i+1)) for i in range(4)]
            proj_dates = pd.date_range(start=earnings.index[-1]+pd.Timedelta(days=1), periods=4, freq='Q')
            fwd_df = pd.DataFrame({"TTM_EPS": proj_eps}, index=proj_dates)
            earnings = pd.concat([earnings, fwd_df])
        
        # Intrinsic Value
        earnings["Intrinsic"] = earnings["TTM_EPS"] * pe_ratio
        intrinsic = earnings["Intrinsic"].resample("D").ffill()
        intrinsic = intrinsic[intrinsic.index >= price.index.min()]
        latest_intrinsic = intrinsic[-1]
        
        # % Difference
        diff_percent = (current_price - latest_intrinsic) / latest_intrinsic * 100
        status = "Undervalued" if current_price < latest_intrinsic else "Overvalued"
        
        summary.append([ticker, round(current_price,2), round(latest_intrinsic,2), round(diff_percent,1), status])
        
    except:
        summary.append([ticker, "Error", "Error", "Error", "Error"])

# --- Display Watchlist Table ---
df_summary = pd.DataFrame(summary, columns=["Ticker", "Current Price", "Intrinsic Value", "% Difference", "Status"])
st.dataframe(df_summary)

# --- Plot charts below ---
for ticker in tickers:
    st.subheader(f"{ticker}")
    try:
        stock = yf.Ticker(ticker)
        price = stock.history(period="2y")["Close"]
        earnings = stock.quarterly_earnings
        earnings.index = pd.to_datetime(earnings.index)
        earnings["TTM_EPS"] = earnings["Earnings"].rolling(4).sum()
        
        # Forward EPS projection
        fwd_growth = stock.info.get("earningsQuarterlyGrowth", None)
        if fwd_growth:
            last_eps = earnings["TTM_EPS"].iloc[-1]
            proj_eps = [last_eps * ((1 + fwd_growth) ** (i+1)) for i in range(4)]
            proj_dates = pd.date_range(start=earnings.index[-1]+pd.Timedelta(days=1), periods=4, freq='Q')
            fwd_df = pd.DataFrame({"TTM_EPS": proj_eps}, index=proj_dates)
            earnings = pd.concat([earnings, fwd_df])
        
        earnings["Intrinsic"] = earnings["TTM_EPS"] * pe_ratio
        intrinsic = earnings["Intrinsic"].resample("D").ffill()
        intrinsic = intrinsic[intrinsic.index >= price.index.min()]
        
        # Plot chart
        fig, ax = plt.subplots(figsize=(10,5))
        ax.plot(price.index, price, label="Stock Price", linewidth=2)
        ax.plot(intrinsic.index, intrinsic, label=f"Intrinsic Value (EPS × {pe_ratio})", color='red', linewidth=2)
        ax.fill_between(intrinsic.index, price.reindex(intrinsic.index, method='ffill'),
                        intrinsic, where=(price.reindex(intrinsic.index, method='ffill') < intrinsic),
                        color='green', alpha=0.2, label='Undervalued')
        ax.fill_between(intrinsic.index, price.reindex(intrinsic.index, method='ffill'),
                        intrinsic, where=(price.reindex(intrinsic.index, method='ffill') > intrinsic),
                        color='red', alpha=0.1, label='Overvalued')
        ax.set_ylabel("Price ($)")
        ax.legend()
        ax.grid(True)
        st.pyplot(fig)
        
    except Exception as e:
        st.error(f"Error plotting {ticker}: {e}")
