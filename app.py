# Libraries
import pandas as pd
import numpy as np
from io import BytesIO
import streamlit as st
import plotly.express as px

# Streamlit setup
st.set_page_config(page_title="DLA Demand Automation", layout="wide")
st.title("📌 DLA Demand Automation Tool")

# File uploads
demand_file = st.sidebar.file_uploader("📂 Upload DLA Demand Excel File", type=["xlsx"])
lang_file = st.sidebar.file_uploader("📂 Upload State-Language Mapping File", type=["xlsx"])

# Month/Year selection
months = ["January","February","March","April","May","June","July","August",
          "September","October","November","December"]
month_selected = st.sidebar.selectbox("📅 Select Month", months, index=7)  # Default August
year = st.sidebar.selectbox("📅 Select Year", list(range(2023,2031)), index=2)  # Default 2025

# Process button
process_btn = st.sidebar.button("🚀 Process Data")

if process_btn and demand_file and lang_file:
    # Read files
    DLA_demand = pd.read_excel(demand_file, sheet_name='Data')
    Language = pd.read_excel(lang_file)
    
    # Keep necessary columns
    DLA_demand = DLA_demand[['Loan ID','State','Branch Name','Branch Code','Demand Date',
                             'Mode of Repayment','EMI Amount','Mobile Number']]
    
    # Mobile number cleaning
    DLA_demand['Mobile Number'] = DLA_demand['Mobile Number'].astype('Int64')
    DLA_demand['Mobile Number'] = np.where(
        DLA_demand['Mobile Number'].astype(str).str.len() == 12,
        DLA_demand['Mobile Number'].astype(str).str[-10:], 
        DLA_demand['Mobile Number']
    )
    DLA_demand['Mobile Number'] = DLA_demand['Mobile Number'].astype(str).replace(r"\.0$", "", regex=True)
    DLA_demand = DLA_demand[DLA_demand['Mobile Number'].astype(str).str.len() == 10]
    
    # Template assignment
    DLA_demand['Mode of Repayment'] = DLA_demand['Mode of Repayment'].astype(str).str.upper()
    DLA_demand['template'] = np.where(
        DLA_demand['Mode of Repayment'] == 'CASH',
        'Loan Installment-Future Access Generic-short - Allready Paid',
        'Loan Installment-Future Access Cashless-short - Allready Paid'
    )
    
    DLA_demand['send_on'] = pd.NA
    
    # Format day_of_month as dd-mm-yyyy string
    DLA_demand['Demand Date'] = pd.to_datetime(DLA_demand['Demand Date'], errors='coerce')
    DLA_demand['day_of_month'] = DLA_demand['Demand Date'].dt.strftime('%d-%m-%Y')
    DLA_demand['month'] = month_selected
    DLA_demand['Branch Code'] = DLA_demand['Branch Code'].astype(str).str.zfill(4)
    
    # Merge language file
    Language['OurBranchID'] = Language['OurBranchID'].astype(str).str.zfill(4)
    Language.rename({'OurBranchID':'Branch Code'}, axis=1, inplace=True)
    DLA_demand = pd.merge(DLA_demand, Language[['Branch Code','Lang']], on='Branch Code', how='left')
    
    # Add Tags
    DLA_demand['Tag2'] = 'DLA'
    
    # Rename columns
    DLA_demand.rename(columns={
        'Loan ID':'Tag1',
        'State':'Tag3',
        'Branch Name':'Tag4',
        'Branch Code':'Tag5',
        'EMI Amount':'installment_amount',
        'Mobile Number':'phone_number',
        'Lang':'language'
    }, inplace=True)
    
    # Final column order
    DLA_demand = DLA_demand[['phone_number','send_on','Tag1','Tag2','Tag3','Tag4','Tag5',
                             'template','language','month','day_of_month','installment_amount']]
    
    # ---------------- DASHBOARD ----------------
    st.subheader("📊 Dashboard Overview")
    
    # Daily summary
    daily_summary = DLA_demand.groupby('day_of_month')['installment_amount'].sum().reset_index()
    daily_summary.rename(columns={'day_of_month':'Date','installment_amount':'Total Amount'}, inplace=True)
    
    fig1 = px.bar(daily_summary, x='Date', y='Total Amount',
                  title="💰 Daily Installment Amount",
                  labels={"Date":"Date","Total Amount":"Total Amount"})
    st.plotly_chart(fig1, use_container_width=True)
    
    # Template summary
    template_counts = DLA_demand['template'].value_counts()
    col1, col2 = st.columns(2)
    col1.metric("📌 Total Accounts", len(DLA_demand))
    col2.metric("💵 Template Types", len(template_counts))
    
    fig2 = px.pie(template_counts, names=template_counts.index, values=template_counts.values,
                  title="📊 Template-wise Split")
    st.plotly_chart(fig2, use_container_width=True)
    
    # ---------------- EXCEL EXPORT ----------------
    output_bytes = BytesIO()
    DLA_demand.to_excel(output_bytes, index=False)
    
    st.success("✅ Processing Completed! Download your output below.")
    st.download_button(
        label="📥 Download Output Excel",
        data=output_bytes.getvalue(),
        file_name=f"DLA_Demand_{month_selected}_{year}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
