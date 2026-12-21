# Global Fuel Price Terminal (OpenVan.camp)

## Assignment
Developing a Program to Find the Cheapest Gas Station  
Tongwon University — Python Data Analysis Final Exam

## Files
- `config.py` — API endpoints, DB path, fuel types, country codes
- `collector.py` — Fetches fuel price data from OpenVan.camp API
- `processor.py` — SQLite persistence & sorting
- `streamlit_app.py` — Web GUI (Live URL)
- `app.py` — Desktop GUI (Tkinter, packaged as `.exe`)

## Live URL
https://YOUR-APP-NAME.streamlit.app

## Run Locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py