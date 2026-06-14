import streamlit as st
import pandas as pd
import sqlite3
from fpdf import FPDF

# --- Connect to SQLite (swap with PostgreSQL for cloud) ---
conn = sqlite3.connect("foreman_reports.db")
c = conn.cursor()

# --- Create tables if not exist ---
c.execute("""CREATE TABLE IF NOT EXISTS production (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT, contract TEXT,
    description TEXT, unit TEXT,
    quantity REAL, rate REAL,
    chainage_from TEXT, chainage_to TEXT,
    turnover REAL)""")

c.execute("""CREATE TABLE IF NOT EXISTS personnel (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT, contract TEXT,
    role TEXT, qty INTEGER,
    rate REAL, cost REAL, overtime REAL)""")

c.execute("""CREATE TABLE IF NOT EXISTS plant (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT, contract TEXT,
    item TEXT, qty INTEGER,
    rate REAL, cost REAL, comments TEXT)""")

c.execute("""CREATE TABLE IF NOT EXISTS summary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT, contract TEXT,
    total_day_cost REAL, profit_loss REAL)""")

conn.commit()

# --- Streamlit UI ---
st.title("Foreman Daily Report")

contract = st.text_input("Contract No.", "001-160-2018/R")
date = st.date_input("Date")

# Production form
st.header("Production")
with st.form("prod_form"):
    desc = st.text_input("Description")
    unit = st.text_input("Unit")
    qty = st.number_input("Quantity", min_value=0.0)
    rate = st.number_input("Rate (R)", min_value=0.0)
    chain_from = st.text_input("Chainage From")
    chain_to = st.text_input("Chainage To")
    submit_prod = st.form_submit_button("Save Production")
    if submit_prod:
        turnover = qty * rate
        c.execute("INSERT INTO production (date, contract, description, unit, quantity, rate, chainage_from, chainage_to, turnover) VALUES (?,?,?,?,?,?,?,?,?)",
                  (str(date), contract, desc, unit, qty, rate, chain_from, chain_to, turnover))
        conn.commit()
        st.success("Production record saved!")

# Personnel form
st.header("Personnel")
roles = ["Supervisor","Skilled Labour","Flagmen","Unskilled Labour"]
for role in roles:
    qty = st.number_input(f"{role} Qty", min_value=0, step=1)
    rate = st.number_input(f"{role} Rate (R)", min_value=0.0)
    if st.button(f"Save {role}"):
        cost = qty * rate
        c.execute("INSERT INTO personnel (date, contract, role, qty, rate, cost, overtime) VALUES (?,?,?,?,?,?,?)",
                  (str(date), contract, role, qty, rate, cost, 0))
        conn.commit()
        st.success(f"{role} record saved!")

# Plant form
st.header("Plant & Equipment")
with st.form("plant_form"):
    item = st.text_input("Item")
    qty = st.number_input("Qty", min_value=0)
    rate = st.number_input("Rate (R)", min_value=0.0)
    comments = st.text_input("Comments")
    submit_plant = st.form_submit_button("Save Plant")
    if submit_plant:
        cost = qty * rate
        c.execute("INSERT INTO plant (date, contract, item, qty, rate, cost, comments) VALUES (?,?,?,?,?,?,?)",
                  (str(date), contract, item, qty, rate, cost, comments))
        conn.commit()
        st.success("Plant record saved!")

# Summary export
st.header("Summary & Export")
if st.button("Generate Summary"):
    prod_total = pd.read_sql("SELECT SUM(turnover) as total FROM production WHERE contract=? AND date=?", conn, params=(contract, str(date))).iloc[0,0] or 0
    pers_total = pd.read_sql("SELECT SUM(cost) as total FROM personnel WHERE contract=? AND date=?", conn, params=(contract, str(date))).iloc[0,0] or 0
    plant_total = pd.read_sql("SELECT SUM(cost) as total FROM plant WHERE contract=? AND date=?", conn, params=(contract, str(date))).iloc[0,0] or 0
    total_day_cost = prod_total + pers_total + plant_total
    c.execute("INSERT INTO summary (date, contract, total_day_cost, profit_loss) VALUES (?,?,?,?)",
              (str(date), contract, total_day_cost, 0))
    conn.commit()
    st.write("Total Day Cost: R", total_day_cost)

    # PDF Export
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt=f"Foreman Report - {contract} ({date})", ln=True, align="C")
    pdf.cell(200, 10, txt=f"Total Day Cost: R{total_day_cost}", ln=True)
    pdf_bytes = pdf.output(dest="S").encode("latin-1")

    st.download_button("Download PDF", data=pdf_bytes, file_name="foreman_report.pdf", mime="application/pdf")
