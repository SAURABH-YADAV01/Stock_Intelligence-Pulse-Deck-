# Stock Data Intelligence Dashboard

A mini financial data platform built for the Jarnox software intern assignment. It includes:

- cleaned stock-market style data for multiple companies
- Python REST APIs
- SQLite storage
- a lightweight browser dashboard
- required metrics plus custom volatility and sentiment insights

## Features

- `GET /companies` returns all tracked companies
- `GET /data/{symbol}` returns recent stock data with metrics
- `GET /summary/{symbol}` returns 52-week high/low and average close
- `GET /compare?symbol1=INFY&symbol2=TCS` compares two companies and returns correlation
- `GET /market-overview` returns latest movers for the dashboard board
- `GET /insights/{symbol}` returns AI-style narrative insights
- `GET /assistant?symbol=INFY&question=What%20is%20the%20risk%20level%3F` returns a copilot response
- dashboard with company list, day filters, compare mode, market board, and AI copilot

## Data Preparation

The app fetches real daily stock data from Yahoo Finance for:

- INFY
- TCS
- RELIANCE
- HDFCBANK
- ICICIBANK
- SBIN

Yahoo Finance tickers used:

- `INFY.NS`
- `TCS.NS`
- `RELIANCE.NS`
- `HDFCBANK.NS`
- `ICICIBANK.NS`
- `SBIN.NS`

Cleaning and transformation steps:

1. converts date and numeric fields into proper formats
2. fills missing values using forward/backward fill
3. computes daily return
4. computes 7-day moving average
5. computes rolling 52-week high and low
6. adds a custom volatility score
7. adds a custom sentiment index
8. stores the final dataset in SQLite

## Run Locally

```bash
pip install -r requirements.txt
python3 main.py
```

Open `http://127.0.0.1:8000`

Create a project `.env` file in the root folder so you do not need to export the key every time:

```env
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Optional model override:

```bash
export GROQ_MODEL="llama-3.3-70b-versatile"
```

## API Examples

```bash
curl http://127.0.0.1:8000/companies
curl "http://127.0.0.1:8000/data/INFY?days=30"
curl http://127.0.0.1:8000/summary/TCS
curl "http://127.0.0.1:8000/compare?symbol1=INFY&symbol2=TCS"
```

## Project Structure

```text
.
├── data_pipeline.py
├── main.py
├── requirements.txt
├── README.md
└── frontend/
    └── index.html
```

## Notes

- This version uses real Yahoo Finance market data and does not require API keys.
- Internet access is required the first time the database is rebuilt.
- The AI copilot uses the Groq API when `GROQ_API_KEY` is set.
- Without a Groq key, the copilot falls back to the local rule-based assistant so the UI still works.
- SQLite is used for simple local setup and easy review.
