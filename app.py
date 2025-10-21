import streamlit as st
st.set_page_config(
    page_title="Mary Kay Produkt Bestandsführung 💕",
    page_icon="https://raw.githubusercontent.com/malouhuber55-bit/mk-bestand/main/AppIcon.png",
    layout="wide"
)

import pandas as pd
import numpy as np
from datetime import datetime, date
from pathlib import Path

def inject_mk_style():
    st.markdown("""
    <style>
    /* Überschriften zart-rosa */
    div[data-testid="stMarkdownContainer"] h1, 
    div[data-testid="stMarkdownContainer"] h2, 
    div[data-testid="stMarkdownContainer"] h3 {
        color: #e91e63;
        letter-spacing: .2px;
    }

    /* Buttons – Mary Kay Pink, weich & leichtes Glow */
    .stButton>button {
        background: #e91e63 !important;
        color: #fff !important;
        border: 0 !important;
        border-radius: 12px !important;
        padding: .6rem 1rem !important;
        font-weight: 600 !important;
        box-shadow: 0 6px 14px rgba(233, 30, 99, .18) !important;
    }
    .stButton>button:hover {
        filter: brightness(1.05);
        box-shadow: 0 8px 18px rgba(233, 30, 99, .28) !important;
    }

    /* Tabellenkopf leicht rosa */
    thead tr th { 
        background: #ffe4ef !important; 
        color: #2b2b2b !important;
    }

    /* Sidebar soft rosa */
    section[data-testid="stSidebar"] {
        background: #ffe4ef !important;
    }

    /* Herz-Trenner (optional verwendbar) */
    .mk-divider {
        margin: .8rem 0 1.2rem 0; 
        height: 1px; 
        background: linear-gradient(90deg, transparent, #e91e63, transparent);
        position: relative;
    }
    .mk-divider:after {
        content: "❤";
        position: absolute; 
        left: 50%; top: -10px; 
        transform: translateX(-50%);
        color: #e91e63; 
        font-size: 14px; 
        background: #fff8fb; 
        padding: 0 .25rem;
    }
/* Karten, Container & Boxen */
div[data-testid="stVerticalBlock"] > div {
    background-color: #fff8fb !important;
    border-radius: 16px !important;
    padding: 1.2rem !important;
    box-shadow: 0 3px 10px rgba(233, 30, 99, 0.1) !important;
    margin-bottom: 1.5rem !important;
}

/* Sidebar Titel Herz-Icon */
section[data-testid="stSidebar"]::before {
    content: "💖 Malou’s MK Bereich";
    display: block;
    text-align: center;
    font-weight: 600;
    color: #e91e63;
    margin: 1rem 0;
}

/* Sidebar Glanz */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #ffe4ef 0%, #fff8fb 100%) !important;
    box-shadow: 4px 0 10px rgba(233, 30, 99, 0.05) !important;
}

    </style>
    """, unsafe_allow_html=True)

# File paths
BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
REPORTS = BASE / "reports"
PRODUCTS_CSV = DATA / "products.csv"
MOVEMENTS_CSV = DATA / "inventory_movements.csv"

DISCOUNT_MAP = {
    "0% (0 € Einkaufswert)": 0.0,   # Sonderfall: 0%-Tier erzeugt 0€ Einkaufswert
    "40% auf Einkaufswert": 0.60,
    "45% auf Einkaufswert": 0.55,
    "50% auf Einkaufswert": 0.50,
    "60% auf Einkaufswert": 0.40,
}

def load_products():
    if PRODUCTS_CSV.exists():
        return pd.read_csv(PRODUCTS_CSV)
    return pd.DataFrame(columns=["product_id","name","unit_price","default_discount","mhd_tracking"])

def save_products(df):
    df.to_csv(PRODUCTS_CSV, index=False)

def load_movements():
    if MOVEMENTS_CSV.exists():
        return pd.read_csv(MOVEMENTS_CSV)
    return pd.DataFrame(columns=["timestamp","product_id","type","qty","discount_tier","unit_price","value_factor","mhd","comment"])

def save_movements(df):
    df.to_csv(MOVEMENTS_CSV, index=False)

def compute_stock(products, movements, until_dt=None):
    """Return current stock and computed values per product_id. until_dt filters by date."""
    if products.empty:
        return pd.DataFrame(columns=["product_id","name","unit_price","stock_qty","stock_value","avg_unit_cost"])

    mv = movements.copy()
    if until_dt is not None and not mv.empty:
        mv = mv[pd.to_datetime(mv["timestamp"]) <= until_dt]

    # Value per movement = qty * unit_price * value_factor
    if not mv.empty:
        mv["value"] = mv["qty"].astype(float) * mv["unit_price"].astype(float) * mv["value_factor"].astype(float)
    else:
        mv["value"] = pd.Series(dtype=float)

    # Summen immer mit Namen (Fix für "Series without a name")
    if not mv.empty:
        qty_sum = mv.groupby("product_id")["qty"].sum(); qty_sum.name = "stock_qty"
        val_sum = mv.groupby("product_id")["value"].sum(); val_sum.name = "stock_value"
    else:
        qty_sum = pd.Series(dtype=float, name="stock_qty")
        val_sum = pd.Series(dtype=float, name="stock_value")

    out = products[["product_id","name","unit_price"]].copy()
    out = out.merge(qty_sum, left_on="product_id", right_index=True, how="left")
    out = out.merge(val_sum, left_on="product_id", right_index=True, how="left")
    out["stock_qty"] = out["stock_qty"].fillna(0.0)
    out["stock_value"] = out["stock_value"].fillna(0.0)
    out["avg_unit_cost"] = np.where(out["stock_qty"]>0, out["stock_value"]/out["stock_qty"], 0.0)
    return out

def book_movement(product_id, qty, discount_label, unit_price, mhd="", mtype="Buchung", comment=""):
    """Create a movement row (positive=Zugang, negative=Abgang)."""
    value_factor = DISCOUNT_MAP.get(discount_label, 1.0)
    row = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "product_id": int(product_id),
        "type": mtype,
        "qty": float(qty),
        "discount_tier": discount_label,
        "unit_price": float(unit_price),
        "value_factor": float(value_factor),
        "mhd": mhd,
        "comment": comment,
    }
    mv = load_movements()
    mv = pd.concat([mv, pd.DataFrame([row])], ignore_index=True)
    save_movements(mv)

def generate_monthly_report(month:int, year:int, products, movements, path:Path):
    """Create a simple CSV + PDF (ReportLab) for the month."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import cm

    start = datetime(year, month, 1)
    end = datetime(year+1, 1, 1) if month == 12 else datetime(year, month+1, 1)

    prev = compute_stock(products, movements, until_dt=start)
    mv = movements.copy()
    mv["ts"] = pd.to_datetime(mv["timestamp"]) if not mv.empty else pd.Series(dtype="datetime64[ns]")
    mv_month = mv[(mv["ts"]>=start) & (mv["ts"]<end)].copy() if not mv.empty else pd.DataFrame()
    close = compute_stock(products, movements, until_dt=end)

    csv_path = path.with_suffix(".csv")
    snap = close.copy()
    snap["opening_qty"] = prev.set_index("product_id").reindex(snap["product_id"]).fillna(0)["stock_qty"].values
    snap["closing_qty"] = snap["stock_qty"]
    snap["opening_value"] = prev.set_index("product_id").reindex(snap["product_id"]).fillna(0)["stock_value"].values
    snap["closing_value"] = snap["stock_value"]
    snap.to_csv(csv_path, index=False)

    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    left, top = 2*cm, height - 2*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left, top, f"Bestandsbericht {month:02d}/{year}")
    c.setFont("Helvetica", 9)
    c.drawString(left, top-0.6*cm, f"Erstellt am {datetime.now().strftime('%d.%m.%Y %H:%M')}")

    y = top - 1.2*cm
    c.setFont("Helvetica-Bold", 8)
    headers = ["Artikel", "Opening Qty", "Opening €", "Zugänge", "Abgänge", "Abschr.", "Closing Qty", "Closing €"]
    col_w = [7*cm, 2*cm, 2.5*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2.5*cm]
    for i, h in enumerate(headers):
        c.drawString(left + sum(col_w[:i]), y, h)
    y -= 0.4*cm
    c.setFont("Helvetica", 8)

    mv_summ = {}
    if not mv_month.empty:
        mv_month["qty"] = mv_month["qty"].astype(float)
        for pid, grp in mv_month.groupby("product_id"):
            zug = grp.loc[grp["qty"]>0, "qty"].sum()
            abg = -grp.loc[grp["qty"]<0, "qty"].sum()
            abschr = -grp.loc[grp["type"].str.contains("MHD", case=False, na=False), "qty"].sum()
            mv_summ[int(pid)] = (zug, abg, abschr)

    for _, row in snap.iterrows():
        pid = int(row["product_id"])
        name = str(row["name"])[:60]
        opening_qty = prev.loc[prev["product_id"]==pid, "stock_qty"].values[0] if pid in prev["product_id"].values else 0
        opening_val = prev.loc[prev["product_id"]==pid, "stock_value"].values[0] if pid in prev["product_id"]==pid else 0
        opening_val = prev.loc[prev["product_id"]==pid, "stock_value"].values[0] if pid in prev["product_id"].values else 0
        closing_qty = row["closing_qty"]
        closing_val = row["closing_value"]
        zug, abg, abschr = mv_summ.get(pid, (0,0,0))

        vals = [name, f"{opening_qty:.0f}", f"{opening_val:.2f}",
                f"{zug:.0f}", f"{abg:.0f}", f"{abschr:.0f}",
                f"{closing_qty:.0f}", f"{closing_val:.2f}"]
        x = left
        for i, v in enumerate(vals):
            c.drawString(x, y, str(v))
            x += col_w[i]
        y -= 0.35*cm
        if y < 2*cm:
            c.showPage()
            y = top
            c.setFont("Helvetica-Bold", 12)
            c.drawString(left, y, f"Bestandsbericht {month:02d}/{year} (Fortsetzung)")
            y -= 0.8*cm
            c.setFont("Helvetica-Bold", 8)
            for i, h in enumerate(headers):
                c.drawString(left + sum(col_w[:i]), y, h)
            y -= 0.4*cm
            c.setFont("Helvetica", 8)
    c.save()

def ui_book_product(products):
    st.subheader("Buchen: Zugang / Abgang")
    if products.empty:
        st.info("Noch keine Produkte vorhanden. Bitte zuerst Produkte anlegen (Tab „Produkte verwalten“).")
        return

    prod_names = products["name"].tolist()
    sel = st.selectbox("Produkt", prod_names, index=0)
    row = products[products["name"]==sel].iloc[0]
    pid = int(row["product_id"])
    unit_price = float(row["unit_price"])

    col1, col2, col3 = st.columns(3)
    with col1:
        qty = st.number_input("Menge (positiv = Zugang, negativ = Abgang)", value=1, step=1)
    with col2:
        disc_label = st.selectbox("Rabatt / Einkaufswert", list(DISCOUNT_MAP.keys()), index=3)
    with col3:
        mhd = st.date_input("MHD (optional für Zugänge)", value=None)

    comment = st.text_input("Kommentar (optional)", value="")

    c1, c2 = st.columns(2)
    if c1.button("ZUGANG buchen (+)", use_container_width=True, type="primary"):
        q = abs(qty) if qty!=0 else 1
        book_movement(pid, q, disc_label, unit_price, str(mhd) if mhd else "", mtype="Zugang", comment=comment)
        st.success("Zugang gebucht.")
    if c2.button("ABGANG buchen (–)", use_container_width=True):
        q = -abs(qty) if qty!=0 else -1
        book_movement(pid, q, disc_label, unit_price, "", mtype="Abgang", comment=comment)
        st.success("Abgang gebucht.")

    stock = compute_stock(products, load_movements())
    st.write("Aktueller Bestand (Auszug):")
    st.dataframe(stock[stock["product_id"]==pid])

def ui_products():
    st.subheader("Produkte verwalten")
    products = load_products().copy()

    with st.expander("Neues Produkt anlegen"):
        name = st.text_input("Artikelname")
        price = st.number_input("Einzelpreis (€)", min_value=0.0, step=0.10)
        mhd_track = st.checkbox("MHD verfolgen", value=True)
        if st.button("Produkt anlegen", type="primary"):
            if not name.strip():
                st.error("Bitte einen Artikelnamen eingeben.")
            else:
                next_id = 1 if products.empty else (products["product_id"].max()+1)
                row = pd.DataFrame([{
                    "product_id": next_id,
                    "name": name.strip(),
                    "unit_price": price,
                    "default_discount": "0%",
                    "mhd_tracking": mhd_track
                }])
                products = pd.concat([products, row], ignore_index=True)
                save_products(products)
                st.success("Produkt angelegt.")

    st.write("Produktliste:")
    st.dataframe(products)

def ui_mhd():
    st.subheader("MHD & Abschreibungen")
    products = load_products()
    movements = load_movements()
    mv = movements.copy()
    if mv.empty:
        st.info("Keine Bewegungen vorhanden.")
        return
    mv["ts"] = pd.to_datetime(mv["timestamp"])
    zugaenge = mv[(mv["type"]=="Zugang") & (mv["mhd"].astype(str).str.strip()!="")]
    if zugaenge.empty:
        st.info("Keine Zugänge mit MHD vorhanden.")
        return

    st.write("Zugänge mit MHD:")
    st.dataframe(zugaenge[["timestamp","product_id","qty","mhd","discount_tier"]])

    pid = st.selectbox(
        "Produkt für Abschreibung wählen",
        options=products["product_id"].tolist(),
        format_func=lambda i: products.loc[products["product_id"]==i,"name"].iloc[0]
    )
    writeoff_qty = st.number_input("Abschreibungsmenge (negativ wird automatisch genommen)", min_value=0, step=1, value=0)
    if st.button("Abschreibung (MHD überschritten) buchen"):
        if writeoff_qty>0:
            unit_price = float(products.loc[products["product_id"]==pid,"unit_price"].iloc[0])
            book_movement(pid, -abs(writeoff_qty), "0% (0 € Einkaufswert)", unit_price, "", mtype="MHD-Abschreibung", comment="MHD überschritten")
            st.success("Abschreibung gebucht.")
        else:
            st.warning("Bitte eine Menge > 0 eingeben.")

def ui_import():
    st.subheader("Mary Kay Rechnung importieren")
    st.write("Lade eine CSV oder PDF hoch. Für PDF wird Text extrahiert und nach Produktnamen gesucht.")
    file = st.file_uploader("Datei hochladen (CSV oder PDF)", type=["csv","pdf"])
    default_disc = st.selectbox("Rabatt/Einkaufswert für Import", list(DISCOUNT_MAP.keys()), index=3)  # 50% default
    if file is None:
        return
    products = load_products()
    if products.empty:
        st.error("Keine Produkte vorhanden. Bitte zuerst Produkte anlegen oder Excel importieren.")
        return

    name_to_id = {n:i for i,n in zip(products["product_id"], products["name"])}

    if file.type == "text/csv" or file.name.lower().endswith(".csv"):
        df = pd.read_csv(file)
        mapped = 0
        for _, r in df.iterrows():
            name = str(r.get("name","")).strip()
            if name in name_to_id:
                pid = name_to_id[name]
                qty = float(r.get("qty", 0))
                up = float(r.get("unit_price", products.loc[products["product_id"]==pid,"unit_price"].iloc[0]))
                if qty>0:
                    book_movement(pid, qty, default_disc, up, mtype="Zugang", comment="Import Rechnung")
                    mapped += 1
        st.success(f"Import abgeschlossen. {mapped} Positionen übernommen.")
    else:
        try:
            from pdfminer.high_level import extract_text
            txt = extract_text(file)
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
            mapped = 0
            import re
            for name, pid in name_to_id.items():
                pattern = re.compile(re.escape(name), re.IGNORECASE)
                for ln in lines:
                    if pattern.search(ln):
                        m = re.search(r"(\d+)", ln)
                        qty = float(m.group(1)) if m else 1.0
                        up = float(products.loc[products["product_id"]==pid,"unit_price"].iloc[0])
                        book_movement(pid, qty, default_disc, up, mtype="Zugang", comment="Import PDF (heuristisch)")
                        mapped += 1
                        break
            st.success(f"PDF-Import abgeschlossen. {mapped} Positionen erkannt (heuristisch).")
        except Exception as e:
            st.error(f"PDF konnte nicht verarbeitet werden: {e}")

def ui_reports():
    st.subheader("Monatsbericht erstellen (PDF)")
    products = load_products()
    movements = load_movements()
    c1, c2 = st.columns(2)
    month = c1.selectbox("Monat", list(range(1,13)), index=datetime.now().month-1)
    year = c2.number_input("Jahr", min_value=2020, step=1, value=datetime.now().year)
    if st.button("PDF erstellen", type="primary"):
        fname = f"Bestandsbericht_{year}_{month:02d}.pdf"
        out = REPORTS / fname
        generate_monthly_report(month, year, products, movements, out)
        st.success("PDF erstellt.")
        st.download_button("PDF herunterladen", data=open(out, "rb").read(), file_name=fname, mime="application/pdf")

def ui_dashboard():
    st.title("Mary Kay Produkt Bestandsführung 💕")
    st.caption("Schnelles Buchen, klare Auswertungen, monatliche Berichte für’s Finanzamt.")
    tabs = st.tabs(["Buchen", "Produkte verwalten", "MHD & Abschreibungen", "Rechnung importieren", "Monatsbericht"])
    with tabs[0]:
        ui_book_product(load_products())
    with tabs[1]:
        ui_products()
    with tabs[2]:
        ui_mhd()
    with tabs[3]:
        ui_import()
    with tabs[4]:
        ui_reports()

def main():
    st.set_page_config(page_title="💖 Bestandsführung Malou", layout="wide")
    inject_mk_style()
    ui_dashboard()


if __name__ == "__main__":
    main()
