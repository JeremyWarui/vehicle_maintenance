# pylint: disable=invalid-name
"""Dashboard page.

Displays maintenance cost trends, cost by vehicle, maintenance type
distribution, and a table of upcoming services.
"""

from datetime import datetime, timedelta
from typing import cast, List, Dict

import pandas as pd
import streamlit as st

from supabase_client import supabase, normalize_vehicle


st.set_page_config(
    layout="wide"
)


st.title("📊 Dashboard")

records = supabase.table("maintenance_records").select(
    "*, vehicles(registration)").execute().data
if not records:
    st.info("No maintenance data available.")
    st.stop()

# Cast to a typed list for static checkers, then normalize
records_list = cast(List[Dict], records or [])
df = pd.json_normalize(records_list)

# Normalize vehicle display name/identifier using shared helper.
df = normalize_vehicle(df)


st.subheader("💰 Maintenance Cost by Month")
df["service_date"] = pd.to_datetime(df["service_date"], errors="coerce")
# Group by month for the monthly cost trend (use apply to avoid .dt typing warnings)
df["month"] = df["service_date"].apply(
    lambda x: x.to_period("M").astype(str) if pd.notna(x) else ""
)
costs = df.groupby("month")["cost"].sum().reset_index()
st.bar_chart(costs.set_index("month"))

st.subheader("💰 Maintenance Cost by Vehicle")
# Aggregate total maintenance cost per vehicle
vehicle_costs = df.groupby("vehicle")["cost"].sum().reset_index()
vehicle_costs = vehicle_costs.sort_values("cost", ascending=False)
if not vehicle_costs.empty:
    st.bar_chart(vehicle_costs.set_index("vehicle"))
else:
    st.info("No vehicle cost data available.")

st.subheader("🔧 Maintenance Types Distribution")
if "maintenance_type" in df.columns:
    type_counts = df["maintenance_type"].value_counts()
    if not type_counts.empty:
        st.bar_chart(type_counts)
    else:
        st.info("No maintenance type data available.")
else:
    st.info("No maintenance type data available.")

st.subheader("🔧 Services Due in Next 30 Days")
if "next_service_date" in df.columns:
    df["next_service_date"] = pd.to_datetime(
        df["next_service_date"], errors="coerce")
    upcoming = df[df["next_service_date"] <= (
        datetime.today() + timedelta(days=30))].copy()
    if not upcoming.empty:
        # Select columns and keep width within line-length limits
        upcoming_display = upcoming[[
            "vehicle",
            "maintenance_type",
            "description",
            "next_service_date",
            "next_service_mileage",
        ]].copy()
        # Format dates without using `.dt` to keep type-checkers happy
        upcoming_display["next_service_date"] = upcoming_display[
            "next_service_date"].apply(
                lambda x: x.strftime("%Y-%m-%d") if pd.notna(x) else ""
            )
        upcoming_display.columns = [
            "Vehicle",
            "Type",
            "Description",
            "Due Date",
            "Due Mileage",
        ]
        st.dataframe(upcoming_display, width="stretch")
    else:
        st.info("No services due in the next 30 days.")
else:
    st.info("No upcoming service date data available.")
