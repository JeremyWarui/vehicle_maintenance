# Vehicle Maintenance

Simple Streamlit app to track vehicle maintenance events, costs and upcoming services.

Features
- Add vehicles and maintenance records
- View maintenance history with filters and CSV export
- Dashboard with cost trends, cost by vehicle, maintenance type distribution
- Upcoming services table (next 30 days)

Quick start

1. Create and activate a Python virtual environment (recommended):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip3 install -r requirements.txt
```

3. Provide Supabase credentials via `st.secrets` (see Streamlit docs). Example `secrets.toml`:

```toml
[secrets]
SUPABASE_URL = "https://xxxx.supabase.co"
SUPABASE_KEY = "your_service_role_or_anon_key"
```

4. Run the app:

```bash
streamlit run app.py
```

Files
- `app.py` — Landing page and navigation
- `supabase_client.py` — Cached Supabase client helper
- `pages/1_Dashboard.py` — Dashboard visualizations and upcoming services
- `pages/2_Maintenance_Records.py` — Maintenance history, filters, export
- `pages/3_Add_Maintenance_Record.py` — Form to add records
- `pages/4_Add_Vehicle.py` — Form to add vehicles

Notes
- This README is intentionally short — see inline comments in the code for implementation details.
