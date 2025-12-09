"""Top-level landing page for the Vehicle Maintenance app.

Provides a short introduction and links to the multipage
components implemented under the `pages/` directory.
"""

import streamlit as st

st.set_page_config(
    page_title="Vehicle Maintenance System",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 Vehicle Maintenance & Fleet Service Module")

st.markdown("""
Welcome to the **Vehicle Maintenance System**.

Use the sidebar to navigate:
- **Add Maintenance Record**  
- **Dashboard**  
- **Maintenance History**

This module is fully supports:
- Tracking maintenance events  
- Recording service details  
- Viewing upcoming services  
- Analyzing maintenance cost trends  
- Exporting data (CSV/Excel)  

---
""")

# Small UX hint shown on the landing page to orient new users
st.info("Use the left sidebar to choose a page.")
