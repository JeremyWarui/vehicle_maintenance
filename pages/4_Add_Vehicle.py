
# pylint: disable=invalid-name
"""Add Vehicle page.

Provides a simple form to add a vehicle record to the `vehicles` table.
"""

import streamlit as st
from supabase_client import supabase


st.set_page_config(
    layout="wide"
)


st.title("➕ Add Vehicle")

with st.form("vehicle_form"):
    registration = st.text_input("Registration Number")
    make_model = st.text_input("Make & Model")
    fuel_type = st.selectbox(
        "Fuel Type", ["Premium", "Diesel", "Electric", "Hybrid"])
    year = st.number_input("Year of Manufacture",
                           min_value=1980, max_value=2035, value=2010)

    submitted = st.form_submit_button("Save Vehicle")

if submitted:
    data = {
        "registration": registration.upper(),
        "make_model": make_model,
        "fuel_type": fuel_type,
        "year": year
    }

    try:
        # Insert the new vehicle record into the `vehicles` table
        supabase.table("vehicles").insert(data).execute()
        st.success("Vehicle added successfully!")
    except Exception as e:
        # Surface the error message to the user
        st.error(f"Error: {e}")
