"""Supabase client helper.

Creates and caches a Supabase `Client` instance using Streamlit secrets.
"""

from supabase import create_client, Client
import streamlit as st
import pandas as pd

# Supabase client helper
# Provides a cached `supabase` client instance for the app.
# Use `supabase` for queries against the project's database.


@st.cache_resource
def get_supabase_client() -> Client:
    """Return a cached Supabase client using credentials from `st.secrets`.

    The client is created once and reused across Streamlit reruns to avoid
    reinitialization overhead.
    """
    # Read credentials from Streamlit secrets and create client once.
    # Caching ensures the client is reused across Streamlit reruns.
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


supabase = get_supabase_client()


def normalize_vehicle(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure a `vehicle` column exists on a dataframe returned from Supabase.

    Handles the case where queries include a joined `vehicles.registration`
    field (as `vehicles.registration`) or only a `vehicle_id` field. Returns
    the same dataframe with a `vehicle` column (string) added if necessary.
    """
    if "vehicles.registration" in df.columns:
        df = df.rename(columns={"vehicles.registration": "vehicle"})
    else:
        if "vehicle_id" in df.columns:
            # Convert ids to strings for display/selection
            df["vehicle"] = df["vehicle_id"].astype(str)
        else:
            df["vehicle"] = None
    return df
