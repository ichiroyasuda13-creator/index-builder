import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Custom Index Builder", layout="wide")

# --- HELPER FUNCTIONS ---
def get_data(tickers, benchmark, start, end):
    """Fetches Adjusted Close data for constituents and benchmark."""
    try:
        # Clean ticker list
        ticker_list = [t.strip().upper() for t in tickers.split(",")]
        
        # Download data
        # auto_adjust=False ensures we get 'Adj Close'
        data = yf.download(ticker_list, start=start, end=end, auto_adjust=False)['Adj Close']
        bench_data = yf.download(benchmark, start=start, end=end, auto_adjust=False)['Adj Close']
        
        return data, bench_data, ticker_list
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return None, None, None

def calculate_metrics(series):
    """Calculates Total Return, Volatility, Sharpe Ratio, and Max Drawdown."""
    if series.empty:
        return None
    
    # Total Return
    start_val = series.iloc[0]
    end_val = series.iloc[-1]
    total_return = ((end_val - start_val) / start_val) * 100
    
    # Daily Returns
    daily_ret = series.pct_change().dropna()
    
    # Annualized Volatility
    volatility = daily_ret.std() * np.sqrt(252) * 100
    
    # Sharpe Ratio (assuming risk-free rate = 0 for simplicity)
    if daily_ret.std() > 0:
        sharpe = (daily_ret.mean() / daily_ret.std()) * np.sqrt(252)
    else:
        sharpe = 0
        
    # Max Drawdown
    rolling_max = series.cummax()
    drawdown = (series / rolling_max) - 1
    max_drawdown = drawdown.min() * 100
    
    return {
        "Total Return": total_return,
        "Volatility (Ann.)": volatility,
        "Sharpe Ratio": sharpe,
        "Max Drawdown": max_drawdown
    }

def calculate_portfolio_performance(data, weights, initial_capital, rebalance_freq):
    """
    Constructs a portfolio curve based on weights and rebalancing frequency.
    
    weights: dict mapping ticker -> weight (0.0 to 1.0)
    rebalance_freq: str ("None", "Monthly", "Quarterly", "Annually")
    """
    # Align weights with data columns
    weight_vector = pd.Series(weights).reindex(data.columns).fillna(0)
    
    if rebalance_freq == "None (Buy & Hold)":
        # Buy & Hold: Weights apply to initial quantity, then drift
        normalized = data / data.iloc[0]
        # Index = Sum(Norm_Price * Weight) * Capital
        index_curve = normalized.dot(weight_vector) * initial_capital
        return index_curve
    
    else:
        # Periodic Rebalancing
        # Map frequency text to pandas alias
        freq_map = {
            "Monthly": "ME",  # Month End
            "Quarterly": "QE", # Quarter End
            "Annually": "YE"   # Year End
        }
        resample_rule = freq_map.get(rebalance_freq)
        
        if not resample_rule:
            return None

        # Determine rebalance dates
        rebalance_dates = data.resample(resample_rule).last().index
        
        # Add start date to rebalance dates
        rebalance_dates = [data.index[0]] + list(rebalance_dates)
        rebalance_dates = sorted(list(set(rebalance_dates))) # Unique & Sort
        rebalance_dates = [d for d in rebalance_dates if d <= data.index[-1]]
        
        # Simulation
        portfolio_series = pd.Series(index=data.index, dtype=float)
        current_capital = initial_capital
        
        for i in range(len(rebalance_dates) - 1):
            start_date = rebalance_dates[i]
            end_date = rebalance_dates[i+1]
            
            # Slice period
            period_data = data.loc[start_date:end_date]
            
            if period_data.empty:
                continue
                
            # Calculate shares to buy at start of period
            start_prices = period_data.iloc[0]
            allocations = current_capital * weight_vector
            shares = allocations / start_prices
            
            # Calculate value for the period
            period_values = period_data.apply(lambda row: (row * shares).sum(), axis=1)
            
            # Append to master series (handle overlaps carefully)
            if i == 0:
                portfolio_series.loc[period_data.index] = period_values
            else:
                # Skip first day for subsequent periods to avoid duplicate index issues if using concat,
                # but with loc assignment it's usually fine. 
                # Ideally, we stitch them together.
                portfolio_series.loc[period_data.index] = period_values
            
            # Update capital for next rebalance
            current_capital = period_values.iloc[-1]
            
        # Handle any remaining days after last rebalance period
        if rebalance_dates[-1] < data.index[-1]:
            last_date = rebalance_dates[-1]
            remaining_data = data.loc[last_date:]
            
            start_prices = remaining_data.iloc[0]
            allocations = current_capital * weight_vector
            shares = allocations / start_prices
            remaining_values = remaining_data.apply(lambda row: (row * shares).sum(), axis=1)
            portfolio_series.loc[remaining_data.index] = remaining_values

        return portfolio_series.sort_index()

# --- SIDEBAR CONFIG ---
st.sidebar.header("🛠️ Index Configuration")

# 1. Ticker Input
default_tickers = "AAPL, MSFT, GOOG, AMZN, NVDA"
tickers_input = st.sidebar.text_area("1. Enter Tickers", default_tickers, help="Comma separated list of tickers")

# Process tickers immediately to populate Custom Weights
ticker_list = [t.strip().upper() for t in tickers_input.split(",") if t.strip()]

# 2. Weighting Scheme
st.sidebar.subheader("2. Weighting Strategy")
weighting_scheme = st.sidebar.radio("Weighting Type", ["Equal Weight", "Custom Weights"])

final_weights = {}
if weighting_scheme == "Equal Weight":
    if ticker_list:
        w = 1.0 / len(ticker_list)
        final_weights = {t: w for t in ticker_list}
    st.sidebar.info(f"Equal Weight: {100/len(ticker_list):.2f}% each")
else:
    st.sidebar.caption("Edit weights below. Must sum to 1.0")
    # Create DataFrame for editing
    if ticker_list:
        default_w = 1.0 / len(ticker_list)
        weight_df = pd.DataFrame({"Ticker": ticker_list, "Weight": [default_w]*len(ticker_list)})
        
        edited_df = st.sidebar.data_editor(
            weight_df,
            column_config={
                "Weight": st.column_config.NumberColumn(
                    "Weight (0-1)",
                    min_value=0,
                    max_value=1,
                    step=0.05,
                    format="%.2f"
                )
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Validation
        total_weight = edited_df["Weight"].sum()
        if abs(total_weight - 1.0) > 0.01:
            st.sidebar.warning(f"⚠️ Total Weight: {total_weight:.2f} (Should be 1.0)")
        
        final_weights = dict(zip(edited_df["Ticker"], edited_df["Weight"]))
    else:
        st.sidebar.warning("Enter tickers first.")

# 3. Rebalancing
st.sidebar.subheader("3. Rebalancing")
rebalance_freq = st.sidebar.selectbox(
    "Rebalance Frequency",
    ["None (Buy & Hold)", "Monthly", "Quarterly", "Annually"],
    help="How often to reset weights to target."
)

# 4. Other Settings
st.sidebar.subheader("4. Backtest Settings")
benchmark_ticker = st.sidebar.text_input("Benchmark", "SPY")
start_date = st.sidebar.date_input("Start Date", datetime.today() - timedelta(days=365*2))
end_date = st.sidebar.date_input("End Date", datetime.today())
initial_investment = st.sidebar.number_input("Initial Investment ($)", value=10000)

run_btn = st.sidebar.button("🚀 Run Backtest", type="primary")

# --- MAIN APP LOGIC ---
st.title("📈 Pro Index Builder")
st.markdown(f"**Strategy**: {weighting_scheme} | **Rebalancing**: {rebalance_freq}")

if run_btn:
    if not ticker_list:
        st.error("Please enter at least one ticker.")
    else:
        with st.spinner("Fetching market data and simulating portfolio..."):
            # 1. Fetch Data
            stock_data, bench_data, _ = get_data(", ".join(ticker_list), benchmark_ticker, start_date, end_date)
            
            if stock_data is not None and not stock_data.empty:
                # Handle missing data
                stock_data = stock_data.ffill().dropna()
                
                # Align benchmark to stock data dates
                bench_data = bench_data.loc[stock_data.index].ffill()
                
                # 2. Calculate Custom Index Performance
                custom_curve = calculate_portfolio_performance(stock_data, final_weights, initial_investment, rebalance_freq)
                
                if custom_curve is None:
                     st.error("Error calculating portfolio. Check date range or data.")
                else: 
                     # 3. Calculate Benchmark Performance
                    bench_norm = bench_data / bench_data.iloc[0]
                    bench_curve = bench_norm * initial_investment
                    
                    # Ensure Series
                    if isinstance(bench_curve, pd.DataFrame):
                        bench_curve = bench_curve.squeeze()
                    
                    # 4. Combine
                    comparison_df = pd.DataFrame({
                        "Custom Index": custom_curve,
                        f"Benchmark ({benchmark_ticker})": bench_curve
                    })
                    
                    # --- METRICS SECTION ---
                    custom_metrics = calculate_metrics(custom_curve)
                    bench_metrics = calculate_metrics(bench_curve)
                    
                    st.subheader("📊 Performance Metrics")
                    col1, col2, col3, col4 = st.columns(4)
                    
                    def display_metric(col, label, key, custom_dict, bench_dict, fmt=".2f"):
                        val_custom = custom_dict[key]
                        val_bench = bench_dict[key]
                        delta = val_custom - val_bench
                        
                        # Formatting
                        if key == "Sharpe Ratio":
                            suffix = ""
                        else:
                            suffix = "%"
                            
                        col.metric(
                            label,
                            f"{val_custom:{fmt}}{suffix}",
                            f"{delta:{fmt}}{suffix} vs Bench"
                        )

                    display_metric(col1, "Total Return", "Total Return", custom_metrics, bench_metrics)
                    display_metric(col2, "CAGR / Volatility", "Volatility (Ann.)", custom_metrics, bench_metrics)
                    display_metric(col3, "Sharpe Ratio", "Sharpe Ratio", custom_metrics, bench_metrics)
                    display_metric(col4, "Max Drawdown", "Max Drawdown", custom_metrics, bench_metrics)

                    # --- VISUALIZATION ---
                    st.divider()
                    
                    # Chart 1: Performance
                    st.subheader("Performance Curve")
                    fig = px.line(comparison_df, title="Portfolio Value Over Time ($)")
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Chart 2: Drawdown
                    st.subheader("Drawdown Analysis")
                    drawdown_df = pd.DataFrame()
                    drawdown_df["Custom"] = (custom_curve / custom_curve.cummax()) - 1
                    drawdown_df["Benchmark"] = (bench_curve / bench_curve.cummax()) - 1
                    
                    fig_dd = px.area(drawdown_df, title="Underwater Plot (Drawdown)")
                    st.plotly_chart(fig_dd, use_container_width=True)

                    # Data Table
                    st.download_button(
                        label="📥 Download Results (CSV)",
                        data=comparison_df.to_csv().encode('utf-8'),
                        file_name="backtest_results.csv",
                        mime="text/csv",
                    )
                    
                    with st.expander("View Daily Data"):
                        st.dataframe(comparison_df)
                    
            else:
                st.error("No data found. Please check your tickers.")
else:
    st.info("👈 Configure your portfolio in the sidebar to start.")
