import streamlit as st
import pandas as pd
import os
from datetime import datetime, timedelta

# ==========================================================
# SAAS WORKFLOW ORCHESTRATION CONFIGURATIONS
# ==========================================================
TOOL_NAME = "Supplier Data Collection Suite"
TOOL_ICON = "🌐"

# --- THE BUSINESS DATA LOOP REGISTRY ---
DATA_LOOPS = {
    "Inventory Stock Balance": {
        "icon": "📦",
        "description": "Collect current available warehouse quantities and cost prices.",
        "columns": ["Date", "EAN NUMBER", "SAP CODE", "Article Description", "Item Description", "Brand", "Family Name", "Type", "Cost", "Physical Stock"]
    },
    "Price Promotion & Discount Campaigns": {
        "icon": "🔥",
        "description": "Collect upcoming promo deals, marketing funding, and temporary price reductions.",
        "columns": ["Campaign Name", "EAN NUMBER", "Brand", "Product Description", "Regular Cost", "Promo Cost", "Discount %", "Start Date", "End Date", "Funding Notes"]
    },
    "New Product Introductions (NPI)": {
        "icon": "✨",
        "description": "Collect full listing data, specifications, and logistics setups for new items.",
        "columns": ["EAN NUMBER", "Brand", "Model Name", "Long Description", "MSRP Price", "Box Height (cm)", "Box Weight (kg)", "Country of Origin", "Lead Time Days"]
    }
}

CLOUD_STORAGE_DIR = "Data/cloud_supplier_drops"
os.makedirs(CLOUD_STORAGE_DIR, exist_ok=True)

def clean_numeric_fields(val):
    if pd.isna(val): return 0
    val_str = str(val).upper().strip().replace(",", "")
    for suffix in ['EA', 'PCS', 'UNITS', 'UNIT', '%', 'AED', '$']:
        val_str = val_str.replace(suffix, "")
    try:
        if '.' in val_str: return float(val_str.strip())
        return int(float(val_str.strip()))
    except ValueError: 
        return 0

def render_ui():
    st.set_page_config(layout="wide", page_title=TOOL_NAME, page_icon=TOOL_ICON)
    
    url_params = st.query_params

    if "view" in url_params and url_params["view"] == "portal":
        render_public_supplier_portal(url_params)
    else:
        render_manager_dashboard()

# ==========================================================
# WORKSPACE A: PRIVATE CATEGORY MANAGER DASHBOARD
# ==========================================================
def render_manager_dashboard():
    # --- ⬅️ LEFT SIDEBAR COMMAND PORTION ---
    with st.sidebar:
        st.header("⚙️ Command Control Panel")
        st.markdown("Configure options here to generate locked upload channels for partners.")
        st.markdown("---")
        
        # 1. Choose Workflow Objective
        st.markdown("### 🎯 Step 1: Select Loop Objective")
        loop_type = st.selectbox(
            "What type of data are you collecting?",
            list(DATA_LOOPS.keys())
        )
        loop_meta = DATA_LOOPS[loop_type]
        st.caption(f"{loop_meta['icon']} **Focus:** {loop_meta['description']}")
        
        # 2. Input targets
        st.markdown("### 🏢 Step 2: Supplier Configuration")
        vendors_input = st.text_area(
            "Enter Vendor Names (Separated by commas):", 
            placeholder="e.g., SONY, SAMSUNG, APPLE",
            height=100
        )
        
        st.markdown("### ⏳ Step 3: Link Expiration Settings")
        validity_option = st.selectbox(
            "Link Validity Window:",
            ["7 Days", "14 Days", "30 Days", "Permanent (No Expiration)"]
        )
        
        current_time = datetime.now()
        if "7" in validity_option: expiry_date = (current_time + timedelta(days=7)).strftime("%Y-%m-%d")
        elif "14" in validity_option: expiry_date = (current_time + timedelta(days=14)).strftime("%Y-%m-%d")
        elif "30" in validity_option: expiry_date = (current_time + timedelta(days=30)).strftime("%Y-%m-%d")
        else: expiry_date = "never"

        st.markdown("---")
        generate_btn = st.button("🔗 Generate Secure Links", type="primary", use_container_width=True)

    # --- ➡️ RIGHT MAIN DATA PANEL PORTION ---
    st.title(f"{TOOL_ICON} {TOOL_NAME}")
    st.markdown("Automate and control your collection loops with side-locked generation and validation rules.")
    st.markdown("---")

    # If links were generated from the sidebar, display them clearly at the top of the main screen
    if generate_btn:
        if vendors_input:
            vendor_list = [v.strip() for v in vendors_input.split(",") if v.strip()]
            st.success(f"🎉 Generated {len(vendor_list)} Context-Locked secure upload links!")
            
            is_cloud = st.get_option("browser.gatherUsageStats")
            base_url = "https://stock-ingest.onrender.com" if is_cloud else "http://localhost:8501"
            loop_slug = loop_type.lower().replace(" ", "-")[:12]
            
            generated_records = []
            for vendor in vendor_list:
                clean_vendor_slug = vendor.lower().replace(" ", "-")
                public_url = f"{base_url}/?view=portal&loop={loop_slug}&vendor={clean_vendor_slug}&exp={expiry_date}"
                
                generated_records.append({
                    "Data Target Type": loop_type,
                    "Supplier Brand": vendor.upper(),
                    "Valid Until": "Indefinite" if expiry_date == "never" else expiry_date,
                    "Secure Dynamic Link": public_url
                })
            
            res_df = pd.DataFrame(generated_records)
            st.dataframe(res_df, use_container_width=True, hide_index=True)
            st.info("💡 **Copy Tip:** Highlight and copy these secure links right out of the grid to broadcast to your vendors.")
            st.markdown("---")
        else:
            st.warning("Please input at least one vendor name in the sidebar control panel.")

    # Main Dashboard Collection Streams
    cloud_files = [f for f in os.listdir(CLOUD_STORAGE_DIR) if f.endswith('.csv') or f.endswith('.xlsx')]
    
    st.subheader("Master Collection Control Center")
    if not cloud_files:
        st.info("Awaiting uploads. No valid data records dropped off in cloud paths yet.")
    else:
        st.success(f"🔔 Online: {len(cloud_files)} active supplier records stored inside cloud directory.")
        
        # --- SUBMISSION LIST MANAGEMENT PANEL ---
        st.markdown("### 📋 Manage Current Submissions")
        for file_name in cloud_files:
            col_file, col_btn = st.columns([4, 1])
            with col_file:
                st.text(f"📄 {file_name}")
            with col_btn:
                if st.button("🗑️ Delete", key=f"del_{file_name}", type="secondary", use_container_width=True):
                    os.remove(os.path.join(CLOUD_STORAGE_DIR, file_name))
                    st.success(f"Removed {file_name}")
                    st.rerun()
        
        st.markdown("---")
        
        # --- DATA AGGREGATION VIEWS ---
        st.markdown("### 📈 Data Aggregation Hub")
        loop_selection = st.selectbox("Select Business Loop Dataset to View:", list(DATA_LOOPS.keys()))
        loop_prefix = loop_selection.lower().replace(" ", "-")[:12]
        
        matched_dfs = []
        for file_name in cloud_files:
            if file_name.startswith(loop_prefix):
                file_path = os.path.join(CLOUD_STORAGE_DIR, file_name)
                try:
                    df = pd.read_excel(file_path) if file_name.endswith('.xlsx') else pd.read_csv(file_path)
                    matched_dfs.append(df)
                except: pass
        
        if matched_dfs:
            consolidated_df = pd.concat(matched_dfs, ignore_index=True)
            csv_stream = consolidated_df.to_csv(index=False).encode('utf-8')
            
            st.download_button(
                label=f"📥 Download Consolidated {loop_selection} Matrix",
                data=csv_stream,
                file_name=f"Consolidated_{loop_prefix}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True,
                type="primary"
            )
            st.dataframe(consolidated_df, use_container_width=True, hide_index=True)
        else:
            st.info(f"No uploads received yet for the '{loop_selection}' tracking cycle.")

# ==========================================================
# WORKSPACE B: DYNAMIC PUBLIC SUPPLIER PORTAL
# ==========================================================
def render_public_supplier_portal(url_params):
    target_vendor = url_params.get("vendor", "Valued Partner").upper().replace("-", " ")
    expiry_param = url_params.get("exp", "never")
    loop_param = url_params.get("loop", "inven")
    
    active_loop_key = None
    for k in DATA_LOOPS.keys():
        if k.lower().replace(" ", "-").startswith(loop_param):
            active_loop_key = k
            break
            
    if not active_loop_key:
        st.error("Invalid Collection Route Parameter Address Connection.")
        st.stop()
        
    loop_meta = DATA_LOOPS[active_loop_key]
    required_cols = loop_meta["columns"]

    if expiry_param != "never":
        try:
            if datetime.now().date() > datetime.strptime(expiry_param, "%Y-%m-%d").date():
                st.error("🔒 **Access Window Closed**")
                st.stop()
        except ValueError: pass

    st.title(f"{loop_meta['icon']} Dynamic Supplier Secure Submission Portal")
    st.subheader(f"Account Profile Target: {target_vendor}")
    st.info(f"📋 **Requested Document Objective:** {active_loop_key}")
    st.markdown("---")
    
    col_layout_display = " | ".join([f"`{c}`" for c in required_cols])
    st.warning(f"⚠️ **Strict Template Header Formatting Rule:** Your file structure columns must explicitly match this sequence:\n\n{col_layout_display}")
    
    supplier_uploaded_file = st.file_uploader(f"Upload your completed {active_loop_key} ledger document:", type=["xlsx", "csv"])

    if supplier_uploaded_file:
        try:
            df = pd.read_excel(supplier_uploaded_file) if supplier_uploaded_file.name.endswith('.xlsx') else pd.read_csv(supplier_uploaded_file)
            uploaded_headers = [str(c).strip() for c in df.columns]
            missing_cols = [col for col in required_cols if col not in uploaded_headers]
            
            if missing_cols:
                st.error("❌ **Upload Aborted: Header Sequence Discrepancy**")
                st.markdown(f"Your sheet is missing the following mandatory headers: `{missing_cols}`")
            else:
                df = df[required_cols]
                
                for numeric_target in ["Physical Stock", "Cost", "Regular Cost", "Promo Cost", "Discount %", "MSRP Price"]:
                    if numeric_target in df.columns:
                        df[numeric_target] = df[numeric_target].apply(clean_numeric_fields)
                
                df["Supplier Origin Source"] = target_vendor
                df["Collection Loop Focus"] = active_loop_key
                df["Upload Date Time Stamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                
                loop_prefix = loop_param.lower().replace(" ", "-")[:12]
                timestamp_slug = datetime.now().strftime("%Y%m%d_%H%M%S")
                clean_filename = f"{loop_prefix}_{url_params.get('vendor', 'supplier')}_{timestamp_slug}.csv"
                
                df.to_csv(os.path.join(CLOUD_STORAGE_DIR, clean_filename), index=False)
                
                st.balloons()
                st.success(f"✅ Success! Your data entries have been verified and submitted.")
        except Exception as e:
            st.error(f"Error handling secure verification structure: {e}")

if __name__ == "__main__":
    render_ui()
