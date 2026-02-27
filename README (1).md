# Gold Trading Dashboard

A comprehensive Streamlit dashboard for Gold (XAU) trading analysis with technical indicators, sensitivity analysis, and market correlations.

## Features

### 1. Main Dashboard
- **Candlestick Chart** with price action visualization
- **Supertrend Indicator** overlay showing uptrend/downtrend signals
- **RSI (Relative Strength Index)** with configurable moving averages
  - 5-day and 13-day RSI moving averages
  - Overbought/oversold levels (70/30)
- **Volume Bars** color-coded by price direction
- **Buy/Sell Signal Markers** based on AND logic:
  - Buy: Supertrend uptrend AND RSI > 50
  - Sell: Supertrend downtrend AND RSI < 50
- **Real-time Statistics**: Current price, RSI, and signal counts

### 2. Parameter Settings
- **RSI Configuration**: Adjustable period (default: 9)
- **Supertrend Configuration**:
  - ATR Period (default: 2)
  - ATR Multiplier (default: 1.3)
- **RSI Moving Averages**:
  - Short MA (default: 5)
  - Long MA (default: 13)
- **Rolling Correlation Period** (default: 20)
- **Apply/Reset Buttons** for easy parameter management
- **Current Active Parameters Table** for reference

### 3. Sensitivity Analysis
- **Rolling Correlation Graphs** tracking Gold's relationship with:
  - Silver (typically positive correlation)
  - Copper (moderate correlation)
  - DXY (Dollar Index, typically negative correlation)
- **Sensitivity Metrics Table** with:
  - Mean correlation
  - Standard deviation
  - Min/max correlation values
  - Current correlation snapshot
- **Interpretation Guide** explaining correlation meanings
- **Recent Sensitivity Changes** tracking correlation trends

### 4. Market Correlations
- **VIX Analysis**:
  - Dual-axis chart showing Gold vs VIX
  - Market regime classification (Low Volatility, Normal, Elevated, High Volatility)
  - Visual regime timeline
- **Asset Correlation Dashboard** with dedicated tabs for:
  - DXY (Dollar Index)
  - Silver
  - Copper
- **Correlation Matrix Heatmap** showing all asset relationships
- **Rolling Correlation Statistics** for each asset pair

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Setup

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install streamlit pandas numpy plotly
```

## Usage

### Running the Dashboard

#### Option 1: Using the launch script (recommended)
```bash
chmod +x run_dashboard.sh
./run_dashboard.sh
```

#### Option 2: Direct command
```bash
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

The dashboard will be available at `http://localhost:8501`

### Data Sources

The dashboard supports two data input methods:

1. **Embedded Data**: Demo data included in the application
2. **Custom CSV Upload**: Upload your own Gold price data

#### CSV Format Requirements
- Separator: semicolon (`;`)
- Date format: `YYYY.MM.DD HH:MM`
- Required columns: Date, Open, High, Low, Close, Volume

Example CSV format:
```csv
Date;Open;High;Low;Close;Volume
2004.06.11 07:00;384;384.3;383.8;384.3;12
2004.06.11 07:30;383.8;384.3;383.3;383.8;32
```

### Supported Timeframes
- 30m (30 minutes)
- 1H (1 hour)
- 4H (4 hours)
- 1D (1 day)

The dashboard automatically resamples data to the selected timeframe.

## Parameter Customization

### Default Parameters
- **RSI Period**: 9
- **ATR Period**: 2
- **ATR Multiplier**: 1.3
- **RSI MA Short**: 5
- **RSI MA Long**: 13
- **Rolling Correlation Period**: 20

### Adjusting Parameters

1. Navigate to the "Parameter Settings" tab
2. Adjust values using the number inputs
3. Click "Apply Changes" to update the dashboard
4. Click "Reset to Defaults" to restore original values

All parameter changes are persisted in the session state and apply across all tabs.

## Trading Signal Logic

### Buy Signal
Triggered when BOTH conditions are met:
- Supertrend shows an uptrend (Trend = 1)
- RSI is above 50

### Sell Signal
Triggered when BOTH conditions are met:
- Supertrend shows a downtrend (Trend = -1)
- RSI is below 50

This AND-based logic helps filter false signals by requiring confirmation from both trend and momentum indicators.

## Sensitivity Analysis Interpretation

### Correlation Coefficient Ranges

**Positive Correlation (+1.0 to 0.0)**
- Values closer to +1.0 indicate strong positive relationship
- Assets move in the same direction
- Example: Gold and Silver typically show positive correlation (0.7-0.9)

**Negative Correlation (0.0 to -1.0)**
- Values closer to -1.0 indicate strong negative relationship
- Assets move in opposite directions
- Example: Gold and DXY often show negative correlation (-0.3 to -0.7)

**Near Zero Correlation**
- Values close to 0 indicate no linear relationship
- Assets move independently

### Use Cases
- **Portfolio Diversification**: Lower correlations suggest better diversification
- **Risk Management**: Understand how Gold responds to macro factors
- **Trading Strategy**: Identify regime changes in asset relationships

## Technical Details

### Supertrend Indicator
- Based on Average True Range (ATR)
- Calculates dynamic support/resistance levels
- Trend changes when price crosses the Supertrend line

### RSI (Relative Strength Index)
- Momentum oscillator measuring speed and magnitude of price changes
- Scale: 0-100
- Overbought: > 70
- Oversold: < 30
- Neutral: 50

### Market Data Generation
For demonstration purposes, the dashboard generates synthetic correlated data for:
- DXY (Dollar Index)
- Silver prices
- Copper prices
- VIX (Volatility Index)

**Note**: In production, replace with real market data feeds.

## Dashboard Layout

```
├── Sidebar
│   ├── Data Source Selection
│   ├── CSV Upload (if custom data selected)
│   └── Timeframe Selection
│
└── Main Content
    ├── Tab 1: Main Dashboard
    │   ├── Price Chart with Supertrend
    │   ├── RSI Chart with MAs
    │   ├── Volume Bars
    │   └── Statistics Metrics
    │
    ├── Tab 2: Parameter Settings
    │   ├── RSI Configuration
    │   ├── Supertrend Configuration
    │   ├── Correlation Settings
    │   └── Apply/Reset Buttons
    │
    ├── Tab 3: Sensitivity Analysis
    │   ├── Rolling Correlation Graph
    │   ├── Sensitivity Metrics Table
    │   ├── Interpretation Guide
    │   └── Recent Changes Metrics
    │
    └── Tab 4: Market Correlations
        ├── VIX & Market Regime Analysis
        ├── Asset Correlation Tabs (DXY, Silver, Copper)
        └── Correlation Matrix Heatmap
```

## Troubleshooting

### Dashboard won't start
- Verify all dependencies are installed: `pip list | grep -E "streamlit|pandas|numpy|plotly"`
- Check Python version: `python --version` (requires 3.8+)

### Charts not rendering
- Clear browser cache
- Try a different browser (Chrome/Firefox recommended)
- Check browser console for JavaScript errors

### CSV upload fails
- Verify semicolon separator
- Check date format matches `YYYY.MM.DD HH:MM`
- Ensure all required columns are present

### Performance issues
- Reduce the data size (limit to recent data)
- Close other browser tabs
- Restart the Streamlit server

## Future Enhancements

Potential improvements for production use:
- Real-time data integration with market APIs
- Additional technical indicators (MACD, Bollinger Bands)
- Backtesting framework for signal validation
- Export functionality for charts and analysis
- Multi-asset support beyond Gold
- Alert system for signal notifications

## License

This dashboard is provided as-is for educational and analytical purposes.

## Support

For issues or questions, please refer to the documentation or create an issue in the project repository.
