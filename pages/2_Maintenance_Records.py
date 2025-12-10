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


def _get_query_params():
    """Return a plain dict of query params in a version-compatible way.

    Newer Streamlit exposes `st.query_params` (dict-like). Older versions
    used `st.experimental_get_query_params()`. Try both and return a simple
    dict to callers.
    """
    if hasattr(st, "query_params"):
        try:
            return dict(st.query_params or {})
        except Exception:
            pass
    if hasattr(st, "experimental_get_query_params"):
        try:
            return st.experimental_get_query_params() or {}
        except Exception:
            pass
    return {}


def _set_query_params(params: dict):
    """Set query params in a version-compatible way.

    Prefer direct assignment to `st.query_params` when available. Fall back
    to `st.experimental_set_query_params` if present. Raise an exception if
    neither is available so callers can fallback to a user-visible message.
    """
    if hasattr(st, "query_params"):
        try:
            # Newer Streamlit allows assigning a dict to `st.query_params`.
            st.query_params = params
            return
        except Exception:
            pass
    if hasattr(st, "experimental_set_query_params"):
        try:
            st.experimental_set_query_params(**params)
            return
        except Exception:
            pass
    raise RuntimeError("No compatible query-params API available")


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


# --- Editable record UI -------------------------------------------------
st.markdown("---")
st.subheader("Edit a Record")

# `df` at this point contains the filtered records and includes the original
# database `id` column (we dropped it only for display). Build a list of
# choices for the user to pick which record to edit.
if df.empty:
    st.info("No records available to edit.")
else:
    options = []
    label_to_index = {}
    for idx, row in df.reset_index(drop=True).iterrows():
        rid = row.get("id")
        vehicle = row.get("vehicle", "")
        sd = row.get("service_date")
        try:
            sd_str = pd.to_datetime(sd, errors="coerce")
            sd_str = sd_str.date().isoformat() if pd.notna(sd_str) else ""
        except Exception:
            sd_str = ""
        typ = row.get("maintenance_type", "")
        label = f"{rid} — {vehicle} — {sd_str} — {typ}"
        options.append(label)
        label_to_index[label] = idx

    selected_label = st.selectbox("Select record to edit", options)
    sel_idx = label_to_index.get(selected_label)
    record = df.reset_index(drop=True).iloc[sel_idx]

    # Build a simple edit form. Use text inputs to avoid Streamlit date widget
    # quirks and keep the form resilient to missing values.
    with st.form("edit_record_form"):
        service_date_in = st.text_input(
            "Service Date (YYYY-MM-DD)",
            value=str(record.get("service_date", "")) or "",
        )
        maintenance_type_in = st.text_input(
            "Maintenance Type", value=str(record.get("maintenance_type", ""))
        )
        description_in = st.text_area(
            "Description", value=str(record.get("description", ""))
        )
        # Mileage may exist as `mileage` or `mileage_service` depending on row
        mileage_val = record.get("mileage", record.get("mileage_service", ""))
        mileage_in = st.text_input("Mileage", value=str(mileage_val) if mileage_val is not None else "")
        next_mileage_in = st.text_input(
            "Next Service Mileage", value=str(record.get("next_service_mileage", ""))
        )
        cost_in = st.text_input("Cost", value=str(record.get("cost", "")))

        submitted = st.form_submit_button("Save changes")

    if submitted:
        # Build payload mapping back to the database column names. Only set
        # keys that have non-empty values (allow clearing by sending empty
        # strings is possible if desired — here we only send values provided).
        payload = {}
        if service_date_in:
            payload["service_date"] = service_date_in
        else:
            payload["service_date"] = None

        payload["maintenance_type"] = maintenance_type_in or None
        payload["description"] = description_in or None

        # Mileage fields: prefer `mileage` column but fall back if needed.
        if mileage_in:
            try:
                payload["mileage_service"] = int(float(mileage_in))
            except Exception:
                payload["mileage_service"] = mileage_in

        if next_mileage_in:
            try:
                payload["next_service_mileage"] = int(float(next_mileage_in))
            except Exception:
                payload["next_service_mileage"] = next_mileage_in

        if cost_in:
            try:
                payload["cost"] = float(cost_in)
            except Exception:
                payload["cost"] = cost_in

        # Persist to Supabase using the cached `supabase` client
        try:
            # Some Supabase client versions (or PostgREST configurations)
            # don't support chaining `.select()` after `.update()` and will
            # raise an attribute error like the one seen in your logs.
            # To be compatible across client versions, perform the UPDATE and
            # then explicitly SELECT the row by id to confirm the change.
            resp = supabase.table("maintenance_records").update(payload).eq("id", record.get("id")).execute()

            # Inspect the response object for error/data fields and act
            # accordingly. Do not print debug information in production.
            resp_data = getattr(resp, "data", None)
            resp_error = getattr(resp, "error", None)

            if resp_error:
                st.error(f"Failed to save changes: {resp_error}")
            else:
                # Query the updated row explicitly to confirm the change and
                # to get a returned representation across client versions.
                try:
                    sel = supabase.table("maintenance_records").select("*").eq("id", record.get("id")).execute()
                    sel_data = getattr(sel, "data", None)
                    sel_err = getattr(sel, "error", None)
                    # Do not expose raw DB responses in production UI
                    if sel_err:
                        st.error(f"Update appeared to run but selecting row failed: {sel_err}")
                    elif sel_data:
                        st.success("Record updated successfully.")
                        try:
                            st.experimental_rerun()
                        except Exception:
                            try:
                                params = _get_query_params()
                                params["_updated"] = [str(pd.Timestamp.now().timestamp())]
                                _set_query_params(params)
                            except Exception:
                                st.info("Please refresh the page to see the updated record.")
                    else:
                        st.info("Update sent — no row was returned by subsequent select. Check database or policies.")
                except Exception as exc2:
                    st.error(f"Error selecting updated row: {exc2}")
        except Exception as exc:  # pragma: no cover - surface runtime issues
            st.error(f"Error while saving changes: {exc}")
