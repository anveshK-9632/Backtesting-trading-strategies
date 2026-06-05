import streamlit as st
import yfinance as yf
import pandas as pd
import math
from backtesting import Backtest
import plotly.graph_objects as go
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Import strategy classes
from DCA_strategy import DCA
from Gap_strategy import GAP
from MA_Crossover_strategy import MA_Cross
from MeanReversion_strategy import Mean_Reversion

# Page configuration
st.set_page_config(page_title="The Quant Compass", layout="wide")

st.title("📈 The Quant Compass")
st.markdown("---")

# Sidebar for inputs
st.sidebar.header("📊 Strategy Configuration")

# 1. Ticker Selection
ticker = st.sidebar.text_input("Ticker Symbol", value="").upper()

# 2. Time Period Selection
period_options = {
    "Select Period": "0y",
    "1 Month": "1mo",
    "3 Months": "3mo", 
    "6 Months": "6mo",
    "1 Year": "1y",
    "2 Years": "2y",
    "3 Years": "3y",
    "5 Years": "5y"
}
selected_period_label = st.sidebar.selectbox("Time Period", list(period_options.keys()))
selected_period = period_options[selected_period_label]

# 3. Strategy Selection
strategy_options = [
    "Dollar Cost Averaging",
    "Gap Strategy",
    "Moving Average Crossover",
    "Mean Reversion"
]
selected_strategy = st.sidebar.selectbox("Strategy", strategy_options)

st.sidebar.markdown("---")

# Strategy Information Dictionary
strategy_info = {
    "Dollar Cost Averaging": {
        "description": """
        📖 **What it does:**  
        Dollar-cost averaging is the practice of systematically investing equal amounts of money at regular intervals, regardless of the price of a security.
        
        🎯 **How it works:**  
        - Buys a fixed dollar amount on a specific day each week
        - Buys more shares when prices are low, fewer shares when prices are high
        - Aims to prevent poorly timed lump sum investments
        
        ⚙️ **Settings Explained:**
        - **Capital Amount:** Total money to invest
        - **Trading Day:** Which day of the week to buy
        - **Amount Per Trade:** How much to invest each trading day
        - **Stop Loss/Take Profit:** Optional risk management (exits at -X% or +X%)
        """,
        "best_for": "Long-term investors, volatile markets, reducing timing risk"
    },
    "Gap Strategy": {
        "description": """
        📖 **What it does:**  
        This strategy leverages price gaps that occur between the previous day's close and the current day's open.
        
        🎯 **How it works:**  
        - Identifies gap-ups (open significantly higher than previous close)
        - Buys at the open price when a gap is detected
        - Uses stop-loss and take-profit to manage each trade
        
        ⚙️ **Settings Explained:**
        - **Capital Amount:** Total money to invest
        - **Percentage of Capital Per Trade:** What % of your capital to use per trade
        - **Minimum Gap (%):** How large a gap is needed to trigger a trade
        - **Stop Loss:** Exit if price drops X% from entry
        - **Take Profit:** Exit if price rises X% from entry
        
        ℹ️ **Note:** Stop Loss/Take Profit is always enabled for this strategy
        """,
        "best_for": "Momentum traders, volatile stocks, gap trading enthusiasts"
    },
    "Moving Average Crossover": {
        "description": """
        📖 **What it does:**  
        A trend-following strategy that uses two moving averages to generate buy and sell signals.
        
        🎯 **How it works:**  
        - **Golden Cross (BUY):** Short MA crosses ABOVE Long MA → Uptrend starting
        - **Death Cross (SELL):** Short MA crosses BELOW Long MA → Downtrend starting
        - Captures medium to long-term trends
        
        ⚙️ **Settings Explained:**
        - **Capital Amount:** Total money to invest
        - **Percentage of Capital Per Trade:** What % to invest per signal
        - **Short MA Period:** Faster moving average (e.g., 10 days)
        - **Long MA Period:** Slower moving average (e.g., 20 days) - must be > Short MA
        - **Stop Loss/Take Profit:** Optional risk management
        """,
        "best_for": "Trend following, swing trading, capturing major market moves"
    },
    "Mean Reversion": {
        "description": """
        📖 **What it does:**  
        Based on the belief that asset prices revert to their historical average over time.
        
        🎯 **How it works:**  
        - Calculates a moving average (e.g., 20-day)
        - **BUY** when price falls significantly BELOW the average (oversold)
        - **SELL/TP** when price rises back to or above the average
        - Works best in range-bound, sideways markets
        
        ⚙️ **Settings Explained:**
        - **Capital Amount:** Total money to invest
        - **Percentage of Capital Per Trade:** What % to invest per signal
        - **MA Period:** Number of days for the moving average
        - **Buy Threshold:** How far below MA to trigger a buy (e.g., 5%)
        - **Sell Threshold:** How far above MA to take profit
        - **Stop Loss/Take Profit:** Optional additional risk management
        """,
        "best_for": "Range-bound markets, mean reversion strategies, dip buying"
    }
}

# Session state to store results
if 'results' not in st.session_state:
    st.session_state.results = None
if 'plot' not in st.session_state:
    st.session_state.plot = None

# Function to fetch data
@st.cache_data
def fetch_data(ticker, period):
    try:
        symbol = yf.Ticker(ticker)
        data = symbol.history(interval="1d", period=period)
        if data.empty:
            st.error(f"No data found for ticker {ticker}")
            return None
        return data
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return None

# Function to display results
def display_results(stats, trades):
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Return", f"{stats['Return [%]']:.2f}%")
        st.metric("Buy & Hold Return", f"{stats['Buy & Hold Return [%]']:.2f}%")
        st.metric("Win Rate", f"{stats['Win Rate [%]']:.2f}%" if pd.notna(stats['Win Rate [%]']) else "N/A")
    
    with col2:
        st.metric("Sharpe Ratio", f"{stats['Sharpe Ratio']:.2f}" if pd.notna(stats['Sharpe Ratio']) else "N/A")
        st.metric("Max Drawdown", f"{stats['Max. Drawdown [%]']:.2f}%")
        st.metric("Number of Trades", int(stats['# Trades']))
    
    with col3:
        st.metric("Total Investment", f"${trades['Size'].sum() * trades['EntryPrice'].mean():,.2f}" if len(trades) > 0 else "$0")
        st.metric("Total P&L", f"${trades['PnL'].sum():,.2f}" if len(trades) > 0 else "$0")
    
    st.markdown("---")
    
    # Display detailed stats
    with st.expander("📊 Detailed Statistics"):
        stats_df = pd.DataFrame({
            "Metric": [
                "Start Date", "End Date", "Duration", "Exposure Time [%]",
                "Equity Final [$]", "Equity Peak [$]", "Return [%]",
                "Buy & Hold Return [%]", "Sharpe Ratio", "Sortino Ratio",
                "Calmar Ratio", "Max Drawdown [%]", "Win Rate [%]",
                "Best Trade [%]", "Worst Trade [%]", "Avg Trade [%]"
            ],
            "Value": [
                str(stats['Start']), str(stats['End']), str(stats['Duration']),
                f"{stats['Exposure Time [%]']:.2f}" if pd.notna(stats['Exposure Time [%]']) else "N/A",
                f"${stats['Equity Final [$]']:,.2f}",
                f"${stats['Equity Peak [$]']:,.2f}",
                f"{stats['Return [%]']:.2f}%",
                f"{stats['Buy & Hold Return [%]']:.2f}%",
                f"{stats['Sharpe Ratio']:.2f}" if pd.notna(stats['Sharpe Ratio']) else "N/A",
                f"{stats['Sortino Ratio']:.2f}" if pd.notna(stats['Sortino Ratio']) else "N/A",
                f"{stats['Calmar Ratio']:.2f}" if pd.notna(stats['Calmar Ratio']) else "N/A",
                f"{stats['Max. Drawdown [%]']:.2f}%",
                f"{stats['Win Rate [%]']:.2f}%" if pd.notna(stats['Win Rate [%]']) else "N/A",
                f"{stats['Best Trade [%]']:.2f}%" if pd.notna(stats['Best Trade [%]']) else "N/A",
                f"{stats['Worst Trade [%]']:.2f}%" if pd.notna(stats['Worst Trade [%]']) else "N/A",
                f"{stats['Avg. Trade [%]']:.2f}%" if pd.notna(stats['Avg. Trade [%]']) else "N/A"
            ]
        })
        st.dataframe(stats_df, use_container_width=True)
    
    # Display trades table
    if len(trades) > 0:
        with st.expander("📝 Trade History"):
            trades_display = trades[['Size', 'EntryPrice', 'ExitPrice', 'PnL', 'ReturnPct']].copy()
            trades_display['ReturnPct'] = trades_display['ReturnPct'].apply(lambda x: f"{x*100:.2f}%")
            trades_display['PnL'] = trades_display['PnL'].apply(lambda x: f"${x:.2f}")
            trades_display.columns = ['Size', 'Entry Price', 'Exit Price', 'P&L', 'Return %']
            st.dataframe(trades_display, use_container_width=True)

# Strategy-specific input forms
def dca_form():
    st.subheader("💰 Dollar Cost Averaging Settings")
    
    # Display strategy info
    with st.expander("ℹ️ About This Strategy", expanded=True):
        st.markdown(strategy_info["Dollar Cost Averaging"]["description"])
        st.info(f"✨ **Best for:** {strategy_info['Dollar Cost Averaging']['best_for']}")
    
    col1, col2 = st.columns(2)
    with col1:
        capital_amount = st.number_input("Capital Amount ($)", value=1000000)
        day = st.selectbox("Trading Day", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        amount_allocated_per_trade = st.number_input("Amount Per Trade ($)", max_value=capital_amount, value=min(5000, capital_amount))
    
    with col2:
        stop_loss_enable = st.toggle("Enable Stop Loss / Take Profit", value=False)
        if stop_loss_enable:
            stop_loss_pct = st.number_input("Stop Loss (%)", min_value=0.0, value=5.0) / 100
            take_profit_pct = st.number_input("Take Profit (%)", min_value=0.0, value=10.0) / 100
        else:
            stop_loss_pct = 0
            take_profit_pct = 0
    
    # Map day to number
    day_map = {"Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3, "Friday": 4}
    investing_day = day_map[day]
    
    if st.button("🚀 Start Backtesting", type="primary", key="dca_btn"):
        with st.spinner("Running backtest..."):
            data = fetch_data(ticker, selected_period)
            if data is not None:
                DCA.amount_allocated_per_trade = amount_allocated_per_trade
                DCA.investing_day = investing_day
                DCA.stop_loss_enable = stop_loss_enable
                DCA.stop_loss_pct = stop_loss_pct
                DCA.take_profit_pct = take_profit_pct
                
                bt = Backtest(data, DCA, cash=capital_amount, trade_on_close=True)
                stats = bt.run()
                
                st.session_state.results = stats
                st.session_state.plot = bt.plot()
                st.rerun()

def gap_form():
    st.subheader("📊 Gap Strategy Settings")
    
    # Display strategy info
    with st.expander("ℹ️ About This Strategy", expanded=True):
        st.markdown(strategy_info["Gap Strategy"]["description"])
        st.info(f"✨ **Best for:** {strategy_info['Gap Strategy']['best_for']}")
    
    col1, col2 = st.columns(2)
    with col1:
        capital_amount = st.number_input("Capital Amount ($)", value=1000000)
        percentage_of_capital = st.number_input("Percentage of Capital Per Trade (%)", min_value=0, max_value=100, value=10)
        gap_needed_to_trade = st.number_input("Minimum Gap (%)", min_value=0.0, value=1.0) / 100
    
    with col2:
        # Stop loss is always enabled for Gap strategy
        st.info("🛡️ Stop Loss / Take Profit is always enabled for Gap Strategy")
        stop_loss_pct = st.number_input("Stop Loss (%)", min_value=0.0, value=5.0) / 100
        take_profit_pct = st.number_input("Take Profit (%)", min_value=0.0, value=10.0) / 100
    
    amount_allocated_per_trade = (percentage_of_capital / 100) * capital_amount
    
    if st.button("🚀 Start Backtesting", type="primary", key="gap_btn"):
        with st.spinner("Running backtest..."):
            data = fetch_data(ticker, selected_period)
            if data is not None:
                GAP.amount_allocated_per_trade = amount_allocated_per_trade
                GAP.gap_needed_to_trade = gap_needed_to_trade
                GAP.stop_loss_enable = True
                GAP.stop_loss_pct = stop_loss_pct
                GAP.take_profit_pct = take_profit_pct
                
                bt = Backtest(data, GAP, cash=capital_amount, trade_on_close=True)
                stats = bt.run()
                
                st.session_state.results = stats
                st.session_state.plot = bt.plot()
                st.rerun()

def ma_crossover_form():
    st.subheader("📈 Moving Average Crossover Settings")
    
    # Display strategy info
    with st.expander("ℹ️ About This Strategy", expanded=True):
        st.markdown(strategy_info["Moving Average Crossover"]["description"])
        st.info(f"✨ **Best for:** {strategy_info['Moving Average Crossover']['best_for']}")
    
    col1, col2 = st.columns(2)
    with col1:
        capital_amount = st.number_input("Capital Amount ($)", value=1000000)
        percentage_of_capital = st.number_input("Percentage of Capital Per Trade (%)", min_value=0, max_value=100, value=10)
        short_ma_period = st.number_input("Short MA Period", min_value=1, value=10, step=1)
    
    with col2:
        long_ma_period = st.number_input("Long MA Period", min_value=short_ma_period + 1, value=max(short_ma_period + 10, 20), step=1)
        stop_loss_enable = st.toggle("Enable Stop Loss / Take Profit", value=False)
        
        if stop_loss_enable:
            stop_loss_pct = st.number_input("Stop Loss (%)", min_value=0.0, value=5.0) / 100
            take_profit_pct = st.number_input("Take Profit (%)", min_value=0.0, value=10.0) / 100
        else:
            stop_loss_pct = 0
            take_profit_pct = 0
    
    amount_allocated_per_trade = (percentage_of_capital / 100) * capital_amount
    
    if st.button("🚀 Start Backtesting", type="primary", key="mac_btn"):
        with st.spinner("Running backtest..."):
            data = fetch_data(ticker, selected_period)
            if data is not None:
                MA_Cross.amount_allocated_per_trade = amount_allocated_per_trade
                MA_Cross.short_ma_period = short_ma_period
                MA_Cross.long_ma_period = long_ma_period
                MA_Cross.stop_loss_enable = stop_loss_enable
                MA_Cross.stop_loss_pct = stop_loss_pct
                MA_Cross.take_profit_pct = take_profit_pct
                
                bt = Backtest(data, MA_Cross, cash=capital_amount, trade_on_close=True)
                stats = bt.run()
                
                st.session_state.results = stats
                st.session_state.plot = bt.plot()
                st.rerun()

def mean_reversion_form():
    st.subheader("🔄 Mean Reversion Settings")
    
    # Display strategy info
    with st.expander("ℹ️ About This Strategy", expanded=True):
        st.markdown(strategy_info["Mean Reversion"]["description"])
        st.info(f"✨ **Best for:** {strategy_info['Mean Reversion']['best_for']}")
    
    col1, col2 = st.columns(2)
    with col1:
        capital_amount = st.number_input("Capital Amount ($)", value=1000000)
        percentage_of_capital = st.number_input("Percentage of Capital Per Trade (%)", min_value=0, max_value=100, value=10)
        ma_period = st.number_input("MA Period (days)", min_value=1, value=20)
    
    with col2:
        buy_threshold = st.number_input("Buy Threshold (%) - Price below MA", min_value=0.0, value=5.0) / 100
        sell_threshold = st.number_input("Sell Threshold (%) - Price above MA", min_value=0.0, value=5.0) / 100
        stop_loss_enable = st.toggle("Enable Stop Loss / Take Profit", value=False)
        
        if stop_loss_enable:
            stop_loss_pct = st.number_input("Stop Loss (%)", min_value=0.0, value=5.0) / 100
            take_profit_pct = st.number_input("Take Profit (%)", min_value=0.0, value=10.0) / 100
        else:
            stop_loss_pct = 0
            take_profit_pct = 0
    
    amount_allocated_per_trade = (percentage_of_capital / 100) * capital_amount
    
    if st.button("🚀 Start Backtesting", type="primary", key="mr_btn"):
        with st.spinner("Running backtest..."):
            data = fetch_data(ticker, selected_period)
            if data is not None:
                Mean_Reversion.amount_allocated_per_trade = amount_allocated_per_trade
                Mean_Reversion.ma_period = ma_period
                Mean_Reversion.buy_threshold = buy_threshold
                Mean_Reversion.sell_threshold = sell_threshold
                Mean_Reversion.stop_loss_enable = stop_loss_enable
                Mean_Reversion.stop_loss_pct = stop_loss_pct
                Mean_Reversion.take_profit_pct = take_profit_pct
                
                bt = Backtest(data, Mean_Reversion, cash=capital_amount, trade_on_close=True)
                stats = bt.run()
                
                st.session_state.results = stats
                st.session_state.plot = bt.plot()
                st.rerun()

# Main area - Display selected strategy form
if selected_strategy == "Dollar Cost Averaging":
    dca_form()
elif selected_strategy == "Gap Strategy":
    gap_form()
elif selected_strategy == "Moving Average Crossover":
    ma_crossover_form()
elif selected_strategy == "Mean Reversion":
    mean_reversion_form()

# Display results if available
if st.session_state.results is not None:
    st.markdown("---")
    st.header("📊 Backtest Results")
    
    trades = st.session_state.results["_trades"]
    display_results(st.session_state.results, trades)
    
    # Add download button for results
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🔄 Clear Results"):
            st.session_state.results = None
            st.session_state.plot = None
            st.rerun()