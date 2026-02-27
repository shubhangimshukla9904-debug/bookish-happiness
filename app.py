import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io

st.set_page_config(page_title="Gold Trading Dashboard", layout="wide")

# Embedded data
EMBEDDED_DATA = """Date;Open;High;Low;Close;Volume
2004.06.11 07:00;384;384.3;383.8;384.3;12
2004.06.11 07:30;383.8;384.3;383.3;383.8;32
2004.06.11 08:00;383.8;384.3;383.5;383.5;28
2004.06.11 08:30;383.3;383.5;383.1;383.1;13
2004.06.11 09:00;383.1;384.1;382.8;383;24
2004.06.11 09:30;383.1;383.3;382.8;383.1;31
2004.06.11 10:00;383;383.6;383;383.6;12
2004.06.11 10:30;383.6;383.8;383.5;383.6;21
2004.06.11 11:00;383.6;383.6;383.5;383.6;12
2004.06.11 11:30;383.6;383.8;383.6;383.6;11
2004.06.11 12:00;383.5;384.1;383.5;383.6;12
2004.06.11 12:30;383.6;383.8;383.3;383.3;8
2004.06.11 13:00;383.6;383.8;383.6;383.8;7
2004.06.11 13:30;383.6;384.3;383.6;384;8
2004.06.11 14:30;383.8;383.8;383.8;383.8;4
2004.06.11 15:00;383.8;384.3;383.8;384.3;3
2004.06.11 15:30;384.3;384.6;384.1;384.6;6
2004.06.11 16:00;384.3;384.8;384.1;384.6;6
2004.06.11 16:30;384.3;384.3;384.1;384.3;13
2004.06.11 17:00;384.1;384.1;384.1;384.1;3
2004.06.11 17:30;384.3;384.3;383.8;383.8;3
2004.06.11 18:30;384.3;384.3;384.1;384.1;3
2004.06.14 01:00;384.3;384.5;384.3;384.3;5
2004.06.14 01:30;384.3;384.5;383.6;383.6;7
2004.06.14 02:00;384.3;384.3;382.6;383.3;35
2004.06.14 02:30;382.8;383.3;382.3;383;25
2004.06.14 03:00;382.8;383.3;382.3;382.3;29
2004.06.14 03:30;382.5;383.1;382.3;382.6;23
2004.06.14 04:00;382.6;383.3;382.6;383;30
2004.06.14 04:30;383.1;383.3;382.8;383;16"""

# Calculate Supertrend
def calculate_supertrend(df, atr_period=2, multiplier=1.3):
    df = df.copy()
    high = df['High']
    low = df['Low']
    close = df['Close']

    # Calculate ATR
    df['H-L'] = high - low
    df['H-PC'] = abs(high - close.shift(1))
    df['L-PC'] = abs(low - close.shift(1))
    df['TR'] = df[['H-L', 'H-PC', 'L-PC']].max(axis=1)
    df['ATR'] = df['TR'].rolling(window=atr_period).mean()

    # Calculate basic bands
    df['Upper_Band'] = ((high + low) / 2) + (multiplier * df['ATR'])
    df['Lower_Band'] = ((high + low) / 2) - (multiplier * df['ATR'])

    # Calculate Supertrend
    df['Supertrend'] = 0.0
    df['Trend'] = 1

    for i in range(atr_period, len(df)):
        if i == atr_period:
            df.loc[df.index[i], 'Supertrend'] = df.loc[df.index[i], 'Lower_Band']
            df.loc[df.index[i], 'Trend'] = 1
        else:
            prev_supertrend = df.loc[df.index[i-1], 'Supertrend']
            prev_trend = df.loc[df.index[i-1], 'Trend']
            curr_close = df.loc[df.index[i], 'Close']
            curr_lower = df.loc[df.index[i], 'Lower_Band']
            curr_upper = df.loc[df.index[i], 'Upper_Band']

            if prev_trend == 1:
                if curr_close <= prev_supertrend:
                    df.loc[df.index[i], 'Supertrend'] = curr_upper
                    df.loc[df.index[i], 'Trend'] = -1
                else:
                    df.loc[df.index[i], 'Supertrend'] = max(curr_lower, prev_supertrend)
                    df.loc[df.index[i], 'Trend'] = 1
            else:
                if curr_close >= prev_supertrend:
                    df.loc[df.index[i], 'Supertrend'] = curr_lower
                    df.loc[df.index[i], 'Trend'] = 1
                else:
                    df.loc[df.index[i], 'Supertrend'] = min(curr_upper, prev_supertrend)
                    df.loc[df.index[i], 'Trend'] = -1

    return df

# Calculate RSI
def calculate_rsi(df, period=9):
    df = df.copy()
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

# Calculate signals
def calculate_signals(df, rsi_period=9, rsi_ma_short=5, rsi_ma_long=13):
    df = df.copy()

    # RSI and MAs
    df['RSI_MA_Short'] = df['RSI'].rolling(window=rsi_ma_short).mean()
    df['RSI_MA_Long'] = df['RSI'].rolling(window=rsi_ma_long).mean()

    # Buy signal: Supertrend uptrend AND RSI > 50
    df['Buy_Signal'] = ((df['Trend'] == 1) & (df['RSI'] > 50)).astype(int)

    # Sell signal: Supertrend downtrend AND RSI < 50
    df['Sell_Signal'] = ((df['Trend'] == -1) & (df['RSI'] < 50)).astype(int)

    return df

# Load and process data
def load_data(uploaded_file=None, timeframe='30m'):
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file, sep=';')
    else:
        df = pd.read_csv(io.StringIO(EMBEDDED_DATA), sep=';')

    df['Date'] = pd.to_datetime(df['Date'], format='%Y.%m.%d %H:%M')
    df = df.sort_values('Date').reset_index(drop=True)

    # Resample based on timeframe
    if timeframe != '30m':
        df.set_index('Date', inplace=True)
        df = df.resample(timeframe).agg({
            'Open': 'first',
            'High': 'max',
            'Low': 'min',
            'Close': 'last',
            'Volume': 'sum'
        }).dropna().reset_index()

    return df

# Calculate rolling correlation
def calculate_rolling_correlation(gold_prices, other_prices, window=20):
    return gold_prices.rolling(window=window).corr(other_prices)

# Generate synthetic market data for demo
def generate_market_data(df):
    np.random.seed(42)
    n = len(df)

    # Generate DXY (inverse correlation with gold)
    dxy = 80 + np.cumsum(np.random.randn(n) * 0.1) - (df['Close'].values - df['Close'].iloc[0]) * 0.01

    # Generate Silver (high correlation with gold)
    silver = 5 + (df['Close'].values - df['Close'].iloc[0]) * 0.013 + np.random.randn(n) * 0.05

    # Generate Copper (moderate correlation with gold)
    copper = 1.2 + (df['Close'].values - df['Close'].iloc[0]) * 0.001 + np.random.randn(n) * 0.02

    # Generate VIX (moderate negative correlation)
    vix = 20 + np.random.randn(n) * 2 - (df['Close'].values - df['Close'].iloc[0]) * 0.005
    vix = np.clip(vix, 10, 80)

    return pd.DataFrame({
        'Date': df['Date'],
        'Gold': df['Close'],
        'DXY': dxy,
        'Silver': silver,
        'Copper': copper,
        'VIX': vix
    })

# Main app
st.title("🥇 Gold Trading Dashboard")

# Sidebar
st.sidebar.header("Settings")

# Data source selection
data_source = st.sidebar.radio("Data Source", ["Embedded Data", "Upload Custom CSV"])

uploaded_file = None
if data_source == "Upload Custom CSV":
    uploaded_file = st.sidebar.file_uploader("Upload CSV", type=['csv'])

# Timeframe selection
timeframe = st.sidebar.selectbox(
    "Timeframe",
    options=['30m', '1H', '4H', '1D'],
    index=0
)

# Create tabs
tabs = st.tabs(["📊 Main Dashboard", "⚙️ Parameter Settings", "🔍 Sensitivity Analysis", "📈 Market Correlations"])

# Load data
df = load_data(uploaded_file, timeframe)

# Initialize session state for parameters
if 'rsi_period' not in st.session_state:
    st.session_state.rsi_period = 9
if 'atr_period' not in st.session_state:
    st.session_state.atr_period = 2
if 'atr_multiplier' not in st.session_state:
    st.session_state.atr_multiplier = 1.3
if 'rsi_ma_short' not in st.session_state:
    st.session_state.rsi_ma_short = 5
if 'rsi_ma_long' not in st.session_state:
    st.session_state.rsi_ma_long = 13
if 'rolling_corr_period' not in st.session_state:
    st.session_state.rolling_corr_period = 20

# TAB 1: Main Dashboard
with tabs[0]:
    st.header("Trading Dashboard")

    # Calculate indicators with current parameters
    df = calculate_supertrend(df, st.session_state.atr_period, st.session_state.atr_multiplier)
    df = calculate_rsi(df, st.session_state.rsi_period)
    df = calculate_signals(df, st.session_state.rsi_period, st.session_state.rsi_ma_short, st.session_state.rsi_ma_long)

    # Create subplots
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.5, 0.25, 0.25],
        subplot_titles=('Price & Supertrend', 'RSI & Moving Averages', 'Volume')
    )

    # Candlestick chart
    fig.add_trace(
        go.Candlestick(
            x=df['Date'],
            open=df['Open'],
            high=df['High'],
            low=df['Low'],
            close=df['Close'],
            name='OHLC'
        ),
        row=1, col=1
    )

    # Supertrend
    uptrend = df[df['Trend'] == 1]
    downtrend = df[df['Trend'] == -1]

    fig.add_trace(
        go.Scatter(
            x=uptrend['Date'],
            y=uptrend['Supertrend'],
            mode='lines',
            name='Uptrend',
            line=dict(color='green', width=2)
        ),
        row=1, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=downtrend['Date'],
            y=downtrend['Supertrend'],
            mode='lines',
            name='Downtrend',
            line=dict(color='red', width=2)
        ),
        row=1, col=1
    )

    # Buy/Sell signals
    buy_signals = df[df['Buy_Signal'] == 1]
    sell_signals = df[df['Sell_Signal'] == 1]

    fig.add_trace(
        go.Scatter(
            x=buy_signals['Date'],
            y=buy_signals['Low'] * 0.999,
            mode='markers',
            name='Buy Signal',
            marker=dict(symbol='triangle-up', size=12, color='green')
        ),
        row=1, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=sell_signals['Date'],
            y=sell_signals['High'] * 1.001,
            mode='markers',
            name='Sell Signal',
            marker=dict(symbol='triangle-down', size=12, color='red')
        ),
        row=1, col=1
    )

    # RSI
    fig.add_trace(
        go.Scatter(
            x=df['Date'],
            y=df['RSI'],
            mode='lines',
            name='RSI',
            line=dict(color='purple', width=2)
        ),
        row=2, col=1
    )

    # RSI MAs
    fig.add_trace(
        go.Scatter(
            x=df['Date'],
            y=df['RSI_MA_Short'],
            mode='lines',
            name=f'RSI MA({st.session_state.rsi_ma_short})',
            line=dict(color='blue', width=1)
        ),
        row=2, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=df['Date'],
            y=df['RSI_MA_Long'],
            mode='lines',
            name=f'RSI MA({st.session_state.rsi_ma_long})',
            line=dict(color='orange', width=1)
        ),
        row=2, col=1
    )

    # RSI levels
    fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
    fig.add_hline(y=50, line_dash="dash", line_color="gray", row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

    # Volume
    colors = ['green' if df.loc[i, 'Close'] >= df.loc[i, 'Open'] else 'red' for i in df.index]
    fig.add_trace(
        go.Bar(
            x=df['Date'],
            y=df['Volume'],
            name='Volume',
            marker_color=colors
        ),
        row=3, col=1
    )

    # Update layout
    fig.update_layout(
        height=900,
        xaxis_rangeslider_visible=False,
        showlegend=True,
        hovermode='x unified'
    )

    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="RSI", row=2, col=1)
    fig.update_yaxes(title_text="Volume", row=3, col=1)

    st.plotly_chart(fig, use_container_width=True)

    # Display statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Current Price", f"${df['Close'].iloc[-1]:.2f}")
    with col2:
        st.metric("Current RSI", f"{df['RSI'].iloc[-1]:.2f}")
    with col3:
        buy_count = df['Buy_Signal'].sum()
        st.metric("Total Buy Signals", buy_count)
    with col4:
        sell_count = df['Sell_Signal'].sum()
        st.metric("Total Sell Signals", sell_count)

# TAB 2: Parameter Settings
with tabs[1]:
    st.header("⚙️ Parameter Settings")

    st.info("Adjust the indicator parameters below. Changes will be reflected in the Main Dashboard.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("RSI Settings")
        new_rsi_period = st.number_input(
            "RSI Period",
            min_value=2,
            max_value=50,
            value=st.session_state.rsi_period,
            step=1,
            help="Period for RSI calculation"
        )

        st.subheader("RSI Moving Averages")
        new_rsi_ma_short = st.number_input(
            "RSI MA Short Period",
            min_value=2,
            max_value=20,
            value=st.session_state.rsi_ma_short,
            step=1,
            help="Short period moving average for RSI"
        )

        new_rsi_ma_long = st.number_input(
            "RSI MA Long Period",
            min_value=5,
            max_value=50,
            value=st.session_state.rsi_ma_long,
            step=1,
            help="Long period moving average for RSI"
        )

    with col2:
        st.subheader("Supertrend Settings")
        new_atr_period = st.number_input(
            "ATR Period",
            min_value=1,
            max_value=50,
            value=st.session_state.atr_period,
            step=1,
            help="Period for ATR calculation in Supertrend"
        )

        new_atr_multiplier = st.number_input(
            "ATR Multiplier",
            min_value=0.5,
            max_value=5.0,
            value=st.session_state.atr_multiplier,
            step=0.1,
            help="Multiplier for ATR in Supertrend"
        )

        st.subheader("Correlation Settings")
        new_rolling_corr_period = st.number_input(
            "Rolling Correlation Period",
            min_value=5,
            max_value=100,
            value=st.session_state.rolling_corr_period,
            step=1,
            help="Window size for rolling correlation calculation"
        )

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("Apply Changes", type="primary", use_container_width=True):
            st.session_state.rsi_period = new_rsi_period
            st.session_state.atr_period = new_atr_period
            st.session_state.atr_multiplier = new_atr_multiplier
            st.session_state.rsi_ma_short = new_rsi_ma_short
            st.session_state.rsi_ma_long = new_rsi_ma_long
            st.session_state.rolling_corr_period = new_rolling_corr_period
            st.success("Parameters updated! Switch to Main Dashboard to see changes.")
            st.rerun()

    with col_btn2:
        if st.button("Reset to Defaults", use_container_width=True):
            st.session_state.rsi_period = 9
            st.session_state.atr_period = 2
            st.session_state.atr_multiplier = 1.3
            st.session_state.rsi_ma_short = 5
            st.session_state.rsi_ma_long = 13
            st.session_state.rolling_corr_period = 20
            st.success("Parameters reset to defaults!")
            st.rerun()

    # Show current parameter values
    st.markdown("---")
    st.subheader("Current Active Parameters")
    param_df = pd.DataFrame({
        'Parameter': ['RSI Period', 'ATR Period', 'ATR Multiplier', 'RSI MA Short', 'RSI MA Long', 'Rolling Correlation Period'],
        'Value': [
            st.session_state.rsi_period,
            st.session_state.atr_period,
            st.session_state.atr_multiplier,
            st.session_state.rsi_ma_short,
            st.session_state.rsi_ma_long,
            st.session_state.rolling_corr_period
        ]
    })
    st.dataframe(param_df, use_container_width=True, hide_index=True)

# TAB 3: Sensitivity Analysis
with tabs[2]:
    st.header("🔍 Sensitivity Analysis")

    st.info("This analysis tracks how Gold becomes more or less responsive to key macro factors (Silver, Copper, DXY) over time.")

    # Generate market data
    market_data = generate_market_data(df)

    # Calculate rolling correlations
    corr_window = st.session_state.rolling_corr_period

    market_data['Corr_Silver'] = calculate_rolling_correlation(
        market_data['Gold'], market_data['Silver'], corr_window
    )
    market_data['Corr_Copper'] = calculate_rolling_correlation(
        market_data['Gold'], market_data['Copper'], corr_window
    )
    market_data['Corr_DXY'] = calculate_rolling_correlation(
        market_data['Gold'], market_data['DXY'], corr_window
    )

    # Sensitivity graph
    fig_sens = go.Figure()

    fig_sens.add_trace(go.Scatter(
        x=market_data['Date'],
        y=market_data['Corr_Silver'],
        mode='lines',
        name='Gold-Silver Correlation',
        line=dict(color='silver', width=2)
    ))

    fig_sens.add_trace(go.Scatter(
        x=market_data['Date'],
        y=market_data['Corr_Copper'],
        mode='lines',
        name='Gold-Copper Correlation',
        line=dict(color='#B87333', width=2)
    ))

    fig_sens.add_trace(go.Scatter(
        x=market_data['Date'],
        y=market_data['Corr_DXY'],
        mode='lines',
        name='Gold-DXY Correlation',
        line=dict(color='green', width=2)
    ))

    fig_sens.add_hline(y=0, line_dash="dash", line_color="black", opacity=0.5)

    fig_sens.update_layout(
        title=f'Rolling Correlation ({corr_window}-period window)',
        xaxis_title='Date',
        yaxis_title='Correlation Coefficient',
        height=500,
        hovermode='x unified'
    )

    st.plotly_chart(fig_sens, use_container_width=True)

    # Sensitivity table
    st.subheader("Sensitivity Metrics Summary")

    sensitivity_stats = pd.DataFrame({
        'Asset': ['Silver', 'Copper', 'DXY'],
        'Mean Correlation': [
            market_data['Corr_Silver'].mean(),
            market_data['Corr_Copper'].mean(),
            market_data['Corr_DXY'].mean()
        ],
        'Std Dev': [
            market_data['Corr_Silver'].std(),
            market_data['Corr_Copper'].std(),
            market_data['Corr_DXY'].std()
        ],
        'Min Correlation': [
            market_data['Corr_Silver'].min(),
            market_data['Corr_Copper'].min(),
            market_data['Corr_DXY'].min()
        ],
        'Max Correlation': [
            market_data['Corr_Silver'].max(),
            market_data['Corr_Copper'].max(),
            market_data['Corr_DXY'].max()
        ],
        'Current Correlation': [
            market_data['Corr_Silver'].iloc[-1],
            market_data['Corr_Copper'].iloc[-1],
            market_data['Corr_DXY'].iloc[-1]
        ]
    })

    st.dataframe(
        sensitivity_stats.style.format({
            'Mean Correlation': '{:.3f}',
            'Std Dev': '{:.3f}',
            'Min Correlation': '{:.3f}',
            'Max Correlation': '{:.3f}',
            'Current Correlation': '{:.3f}'
        }),
        use_container_width=True,
        hide_index=True
    )

    # Interpretation
    st.markdown("---")
    st.subheader("📌 Interpretation Guide")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **Positive Correlation (+1.0 to 0.0):**
        - Assets move in the same direction
        - Higher value = stronger relationship
        - Gold & Silver typically show positive correlation
        """)

    with col2:
        st.markdown("""
        **Negative Correlation (0.0 to -1.0):**
        - Assets move in opposite directions
        - Lower value = stronger inverse relationship
        - Gold & DXY often show negative correlation
        """)

    # Sensitivity changes
    st.markdown("---")
    st.subheader("Recent Sensitivity Changes")

    recent_window = min(20, len(market_data) // 4)
    recent_data = market_data.tail(recent_window)

    change_silver = recent_data['Corr_Silver'].iloc[-1] - recent_data['Corr_Silver'].iloc[0]
    change_copper = recent_data['Corr_Copper'].iloc[-1] - recent_data['Corr_Copper'].iloc[0]
    change_dxy = recent_data['Corr_DXY'].iloc[-1] - recent_data['Corr_DXY'].iloc[0]

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Silver Sensitivity Change",
            f"{recent_data['Corr_Silver'].iloc[-1]:.3f}",
            f"{change_silver:.3f}"
        )

    with col2:
        st.metric(
            "Copper Sensitivity Change",
            f"{recent_data['Corr_Copper'].iloc[-1]:.3f}",
            f"{change_copper:.3f}"
        )

    with col3:
        st.metric(
            "DXY Sensitivity Change",
            f"{recent_data['Corr_DXY'].iloc[-1]:.3f}",
            f"{change_dxy:.3f}"
        )

# TAB 4: Market Correlations
with tabs[3]:
    st.header("📈 Market Correlations & VIX Analysis")

    # Generate market data
    market_data = generate_market_data(df)

    # VIX and Market Regime
    st.subheader("VIX & Market Regime")

    fig_vix = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        row_heights=[0.6, 0.4],
        subplot_titles=('Gold Price vs VIX', 'Market Regime Based on VIX')
    )

    # Gold price
    fig_vix.add_trace(
        go.Scatter(
            x=market_data['Date'],
            y=market_data['Gold'],
            mode='lines',
            name='Gold Price',
            line=dict(color='gold', width=2),
            yaxis='y1'
        ),
        row=1, col=1
    )

    # VIX on secondary axis
    fig_vix.add_trace(
        go.Scatter(
            x=market_data['Date'],
            y=market_data['VIX'],
            mode='lines',
            name='VIX',
            line=dict(color='red', width=2),
            yaxis='y2'
        ),
        row=1, col=1
    )

    # Market regime based on VIX levels
    market_data['Regime'] = pd.cut(
        market_data['VIX'],
        bins=[0, 15, 20, 30, 100],
        labels=['Low Volatility', 'Normal', 'Elevated', 'High Volatility']
    )

    regime_colors = {
        'Low Volatility': 'green',
        'Normal': 'blue',
        'Elevated': 'orange',
        'High Volatility': 'red'
    }

    for regime in market_data['Regime'].unique():
        regime_data = market_data[market_data['Regime'] == regime]
        fig_vix.add_trace(
            go.Scatter(
                x=regime_data['Date'],
                y=[regime] * len(regime_data),
                mode='markers',
                name=regime,
                marker=dict(color=regime_colors[regime], size=8, symbol='square')
            ),
            row=2, col=1
        )

    fig_vix.update_layout(
        height=600,
        hovermode='x unified',
        yaxis2=dict(overlaying='y1', side='right')
    )

    fig_vix.update_yaxes(title_text="Gold Price ($)", row=1, col=1)
    fig_vix.update_yaxes(title_text="VIX", secondary_y=True, row=1, col=1)
    fig_vix.update_yaxes(title_text="Regime", row=2, col=1)

    st.plotly_chart(fig_vix, use_container_width=True)

    # Correlation with DXY, Silver, Copper
    st.markdown("---")
    st.subheader("Asset Correlation Dashboard")

    tab_dxy, tab_silver, tab_copper = st.tabs(["DXY", "Silver", "Copper"])

    with tab_dxy:
        col1, col2 = st.columns([2, 1])

        with col1:
            fig_dxy = make_subplots(specs=[[{"secondary_y": True}]])

            fig_dxy.add_trace(
                go.Scatter(x=market_data['Date'], y=market_data['Gold'], name='Gold', line=dict(color='gold', width=2)),
                secondary_y=False
            )

            fig_dxy.add_trace(
                go.Scatter(x=market_data['Date'], y=market_data['DXY'], name='DXY', line=dict(color='green', width=2)),
                secondary_y=True
            )

            fig_dxy.update_layout(title='Gold vs DXY', height=400, hovermode='x unified')
            fig_dxy.update_yaxes(title_text="Gold Price", secondary_y=False)
            fig_dxy.update_yaxes(title_text="DXY", secondary_y=True)

            st.plotly_chart(fig_dxy, use_container_width=True)

        with col2:
            corr_dxy = market_data[['Gold', 'DXY']].corr().iloc[0, 1]
            st.metric("Overall Correlation", f"{corr_dxy:.3f}")

            st.markdown(f"""
            **Rolling Correlation ({st.session_state.rolling_corr_period}-period)**
            - Current: {market_data['Corr_DXY'].iloc[-1]:.3f}
            - Mean: {market_data['Corr_DXY'].mean():.3f}
            - Std Dev: {market_data['Corr_DXY'].std():.3f}
            """)

    with tab_silver:
        col1, col2 = st.columns([2, 1])

        with col1:
            fig_silver = make_subplots(specs=[[{"secondary_y": True}]])

            fig_silver.add_trace(
                go.Scatter(x=market_data['Date'], y=market_data['Gold'], name='Gold', line=dict(color='gold', width=2)),
                secondary_y=False
            )

            fig_silver.add_trace(
                go.Scatter(x=market_data['Date'], y=market_data['Silver'], name='Silver', line=dict(color='silver', width=2)),
                secondary_y=True
            )

            fig_silver.update_layout(title='Gold vs Silver', height=400, hovermode='x unified')
            fig_silver.update_yaxes(title_text="Gold Price", secondary_y=False)
            fig_silver.update_yaxes(title_text="Silver Price", secondary_y=True)

            st.plotly_chart(fig_silver, use_container_width=True)

        with col2:
            corr_silver = market_data[['Gold', 'Silver']].corr().iloc[0, 1]
            st.metric("Overall Correlation", f"{corr_silver:.3f}")

            st.markdown(f"""
            **Rolling Correlation ({st.session_state.rolling_corr_period}-period)**
            - Current: {market_data['Corr_Silver'].iloc[-1]:.3f}
            - Mean: {market_data['Corr_Silver'].mean():.3f}
            - Std Dev: {market_data['Corr_Silver'].std():.3f}
            """)

    with tab_copper:
        col1, col2 = st.columns([2, 1])

        with col1:
            fig_copper = make_subplots(specs=[[{"secondary_y": True}]])

            fig_copper.add_trace(
                go.Scatter(x=market_data['Date'], y=market_data['Gold'], name='Gold', line=dict(color='gold', width=2)),
                secondary_y=False
            )

            fig_copper.add_trace(
                go.Scatter(x=market_data['Date'], y=market_data['Copper'], name='Copper', line=dict(color='#B87333', width=2)),
                secondary_y=True
            )

            fig_copper.update_layout(title='Gold vs Copper', height=400, hovermode='x unified')
            fig_copper.update_yaxes(title_text="Gold Price", secondary_y=False)
            fig_copper.update_yaxes(title_text="Copper Price", secondary_y=True)

            st.plotly_chart(fig_copper, use_container_width=True)

        with col2:
            corr_copper = market_data[['Gold', 'Copper']].corr().iloc[0, 1]
            st.metric("Overall Correlation", f"{corr_copper:.3f}")

            st.markdown(f"""
            **Rolling Correlation ({st.session_state.rolling_corr_period}-period)**
            - Current: {market_data['Corr_Copper'].iloc[-1]:.3f}
            - Mean: {market_data['Corr_Copper'].mean():.3f}
            - Std Dev: {market_data['Corr_Copper'].std():.3f}
            """)

    # Correlation matrix
    st.markdown("---")
    st.subheader("Correlation Matrix")

    corr_matrix = market_data[['Gold', 'DXY', 'Silver', 'Copper', 'VIX']].corr()

    fig_corr = go.Figure(data=go.Heatmap(
        z=corr_matrix.values,
        x=corr_matrix.columns,
        y=corr_matrix.columns,
        colorscale='RdBu',
        zmid=0,
        text=corr_matrix.values.round(3),
        texttemplate='%{text}',
        textfont={"size": 12},
        colorbar=dict(title="Correlation")
    ))

    fig_corr.update_layout(
        title='Asset Correlation Matrix',
        height=500,
        xaxis_title='',
        yaxis_title=''
    )

    st.plotly_chart(fig_corr, use_container_width=True)

# Footer
st.markdown("---")
st.caption(f"Dashboard Parameters: RSI({st.session_state.rsi_period}) | Supertrend ATR({st.session_state.atr_period}, {st.session_state.atr_multiplier}) | RSI MA({st.session_state.rsi_ma_short}, {st.session_state.rsi_ma_long}) | Rolling Corr({st.session_state.rolling_corr_period})")
