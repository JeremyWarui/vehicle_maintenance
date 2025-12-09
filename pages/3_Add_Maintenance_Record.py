# pylint: disable=invalid-name
"""Add Maintenance Record page.

Presents a form to record a maintenance event for a vehicle. On
successful submission the record is inserted into the
`maintenance_records` table and the user is redirected to the
Maintenance Records page.
"""

from datetime import date

import streamlit as st
import streamlit.components.v1 as components

from supabase_client import supabase

try:
    # Optional helper component to perform client-side redirects
    from streamlit_redirect import redirect as st_redirect
    REDIRECT_AVAILABLE = True
except (ImportError, ModuleNotFoundError):  # optional dependency
    REDIRECT_AVAILABLE = False

st.set_page_config(
    layout="wide"
)

st.title("🛠️ Add Maintenance Record")

vehicles = supabase.table("vehicles").select("*").execute().data
# Build a simple mapping from registration -> vehicle id for the form
vehicle_map = {v["registration"]: v["id"] for v in vehicles}

maintenance_types = ["Repair", "Major Service", "Minor Service", "Replacement"]

with st.form("maintenance_form"):
    vehicle = st.selectbox("Vehicle", list(vehicle_map.keys()))
    service_date = st.date_input("Service Date", date.today())
    maintenance_type = st.selectbox("Maintenance Type", maintenance_types)
    description = st.text_area("Description")
    mileage_service = st.number_input("Mileage at Service", min_value=0)
    next_service_mileage = st.number_input("Next Service Mileage", min_value=0)
    cost = st.number_input("Cost (KES)", min_value=0.0)

    submitted = st.form_submit_button("Save Record")

if submitted:
    data = {
        "vehicle_id": vehicle_map[vehicle],
        "service_date": str(service_date),
        "maintenance_type": maintenance_type,
        "description": description,
        "mileage_service": mileage_service,
        "next_service_mileage": next_service_mileage,
        "cost": cost
    }

    supabase.table("maintenance_records").insert(data).execute()
    st.success("Maintenance record added. Redirecting...")

    if REDIRECT_AVAILABLE:
        try:
            st_redirect("/Maintenance_Records#maintenance-history")
        except Exception:  # pylint: disable=broad-except
            st.info(
                "Saved. Please use the sidebar to navigate to Maintenance History.")
    else:
        # Fallback: insert a tiny JS snippet to change the query param
        # and navigate to the Maintenance_Records page with a fragment.
        try:
            # Constant holding the small JS snippet used as a fallback
            JS_SNIPPET = """
            <script>
            setTimeout(function() {
              const params = new URLSearchParams(window.location.search);
              params.set('page', 'Maintenance_Records');
              // Navigate to the same path with query and fragment
              window.location.href = window.location.pathname + '?' + params.toString() + '#maintenance-history';
            }, 700);
            </script>
            """
            components.html(JS_SNIPPET)
        except Exception:
            if st.button("Go to Maintenance History"):
                st.info(
                    "Please use the sidebar to navigate to the Maintenance History page.")
