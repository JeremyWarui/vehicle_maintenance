# pylint: disable=invalid-name
"""Maintenance Records page.

Lists maintenance history with filtering, overdue highlighting,
and CSV export of the currently-displayed view.
"""

from typing import cast, List, Dict

import streamlit as st
import pandas as pd

from supabase_client import supabase, normalize_vehicle


st.set_page_config(
    layout="wide"
)


st.title("📚 Maintenance History")

records = supabase.table("maintenance_records").select(
    "*, vehicles(registration)").execute().data

if not records:
    st.info("No maintenance records available.")
    st.stop()

# `records` comes from Supabase and is typically a list of mappings.
# Use a typed cast to satisfy static type checkers before normalizing.
records_list = cast(List[Dict], records or [])
df = pd.json_normalize(records_list)

# Normalize vehicle display name/identifier using shared helper.
df = normalize_vehicle(df)

if "vehicle" in df.columns:
    vehicle_vals = df["vehicle"].dropna().astype(str).unique().tolist()
    vehicles = ["All"] + sorted(vehicle_vals) if vehicle_vals else ["All"]
else:
    vehicles = ["All"]

if "maintenance_type" in df.columns:
    maintenance_types = df["maintenance_type"].dropna().unique().tolist()
    maintenance_types = sorted(maintenance_types) if maintenance_types else []
else:
    maintenance_types = []

col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    selected = st.selectbox("Filter by Vehicle", vehicles)
with col2:
    if maintenance_types:
        sel_types = st.multiselect(
            "Maintenance Type",
            options=maintenance_types,
            default=maintenance_types,
        )
    else:
        sel_types = []
        st.info("No maintenance types available")
with col3:
    search_q = st.text_input("Search description")

# Filters: vehicle, maintenance type(s), and free-text search

if selected != "All":
    df = df[df["vehicle"].astype(str) == str(selected)]

if sel_types and "maintenance_type" in df.columns:
    df = df[df["maintenance_type"].isin(sel_types)]

if "service_date" in df.columns:
    df["service_date"] = pd.to_datetime(df["service_date"], errors="coerce")
    min_date = df["service_date"].min()
    max_date = df["service_date"].max()
    start_end = st.date_input(
        "Service Date Range",
        [
            min_date.date() if pd.notna(min_date) else None,
            max_date.date() if pd.notna(max_date) else None,
        ],
    )
    # `st.date_input` returns a list for range selection; guard the shape
    if isinstance(start_end, (list, tuple)) and len(start_end) == 2:
        start, end = start_end
        try:
            if start:
                df = df[df["service_date"] >= pd.to_datetime(start)]
            if end:
                df = df[df["service_date"] <= pd.to_datetime(end)]
        except (TypeError, ValueError):
            # If conversion fails, ignore the range filter
            pass

if search_q and "description" in df.columns:
    # Free-text search against the `description` column
    df = df[df["description"].str.contains(search_q, case=False, na=False)]

drop_cols = [c for c in ["id", "vehicle_id"] if c in df.columns]
if drop_cols:
    df_display = df.drop(columns=drop_cols)
else:
    df_display = df.copy()

rename_map = {
    "vehicle": "Vehicle",
    "service_date": "Service Date",
    "maintenance_type": "Type",
    "description": "Description",
    "mileage": "Mileage",
    "mileage_service": "Mileage",  # Handle alternate column name
    "next_service_mileage": "Next Service Mileage",
    "cost": "Cost",
    "next_service_date": "Next Service",
}
df_display = df_display.rename(columns=rename_map)

# Ensure date columns are proper datetimes so sorting/formatting works
for col in ["Service Date", "Next Service"]:
    if col in df_display.columns:
        df_display[col] = pd.to_datetime(df_display[col], errors="coerce")

if "Cost" in df_display.columns:
    def fmt_cost(x):
        """Format a numeric value as KES currency, or return empty string."""
        try:
            return f"KES {float(x):,.2f}"
        except (TypeError, ValueError):
            return ""

    df_display["Cost"] = df_display["Cost"].apply(fmt_cost)

preferred_order = [
    "Vehicle",
    "Service Date",
    "Type",
    "Description",
    "Mileage",
    "Next Service Mileage",
    "Cost",
]
cols_in_order = [c for c in preferred_order if c in df_display.columns]
cols_in_order += [c for c in df_display.columns if c not in cols_in_order]
df_display = df_display[cols_in_order]

if "Service Date" in df_display.columns:
    df_display = df_display.sort_values(by="Service Date", ascending=False)


def highlight_overdue(row):
    """Return a list of CSS styles for the row; highlight if overdue.

    Expects `row` to be a pandas Series-like mapping with key "Next Service".
    """
    try:
        ns = row.get("Next Service")
        if pd.notna(ns) and pd.to_datetime(ns) < pd.Timestamp.today():
            return ["background-color: #ffecec"] * len(row)
    except (TypeError, ValueError):
        # If parsing fails, treat as not overdue
        pass
    return [""] * len(row)


st.subheader("Maintenance Records")
# Display the styled dataframe; overdue rows will be lightly highlighted
st.dataframe(df_display.style.apply(
    highlight_overdue, axis=1), width="stretch")

st.download_button(
    "Download CSV",
    df_display.to_csv(index=False),
    "maintenance_history.csv",
    "text/csv",
)
