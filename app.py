import streamlit as st
import pandas as pd
import json
import os
from datetime import date, datetime

# --- Configuration ---
st.set_page_config(page_title="Daily Monitoring XPT", layout="wide", page_icon="📊")

# --- Station Config ---
STATION_CONFIG = {
    "DWL1": [
        {"code": "OWL1", "dsp": "TEDM"},
        {"code": "OWL6", "dsp": "TEDM"},
        {"code": "OWL7", "dsp": "FIAL"},
    ],
    "DAC2": [{"code": "OGR1", "dsp": "CO"}],
    "DAR2": [
        {"code": "OAR2", "dsp": "CBR"},
        {"code": "OAR2", "dsp": "TCI"},
        {"code": "OAR5", "dsp": "MHMT"},
        {"code": "OAR5", "dsp": "TCI"},
    ],
    "DWP1": [
        {"code": "OWP5", "dsp": "CO"},
        {"code": "OWP5", "dsp": "IDLF"},
    ],
    "DBG2": [
        {"code": "OBG3", "dsp": "LIMO"},
        {"code": "OBG5", "dsp": "GFTR"},
    ],
    "DNC2": [
        {"code": "OBG7", "dsp": "GROU"},
        {"code": "ONC2", "dsp": "TAXS"},
    ],
    "DNC3": [
        {"code": "ONC3", "dsp": "GMAS"},
        {"code": "ONC3", "dsp": "OCLG"},
        {"code": "ONC8", "dsp": "DLS"},
        {"code": "OAO6", "dsp": "DLS"},
        {"code": "OAO7", "dsp": "TEND"},
    ],
    "DIF5": [
        {"code": "OIF5", "dsp": "MARH"},
        {"code": "OIF6", "dsp": "PRUR"},
    ],
    "DWV1": [
        {"code": "OIF7", "dsp": "TEND"},
        {"code": "OWV1", "dsp": "MUSI"},
        {"code": "OWV3", "dsp": "TEND"},
    ],
    "DWB2": [
        {"code": "OWB1", "dsp": "FIDC"},
        {"code": "OWL3", "dsp": "FIDC"},
    ],
    "DND1": [{"code": "ONC1", "dsp": "ABRU"}],
    "DAO3": [
        {"code": "OAO2", "dsp": "TIMX"},
        {"code": "OAO2", "dsp": "IBDL"},
        {"code": "OBF1", "dsp": "SKTN"},
    ],
}

WAVE_CONFIGS = {
    "OBG3": {"waveCount": 2, "loadTime": 30},
    "OBG5": {"waveCount": 2, "loadTime": 30},
    "OBG7": {"waveCount": 3, "loadTime": 30},
    "ONC2": {"waveCount": 3, "loadTime": 20},
    "ONC3": {"waveCount": 3, "loadTime": 20},
    "ONC8": {"waveCount": 1, "loadTime": 30},
    "OAO6": {"waveCount": 2, "loadTime": 30},
    "OAO7": {"waveCount": 2, "loadTime": 30},
    "OIF5": {"waveCount": 3, "loadTime": 30},
    "OIF6": {"waveCount": 3, "loadTime": 30},
    "OIF7": {"waveCount": 4, "loadTime": 30},
    "OWV1": {"waveCount": 4, "loadTime": 30},
    "OWV3": {"waveCount": 4, "loadTime": 20},
    "OWB1": {"waveCount": 3, "loadTime": 30},
    "OWL3": {"waveCount": 3, "loadTime": 20},
    "ONC1": {"waveCount": 4, "loadTime": 30},
    "OAO2": {"waveCount": 3, "loadTime": 20},
    "OBF1": {"waveCount": 4, "loadTime": 30},
    "OWL1": {"waveCount": 3, "loadTime": 30},
    "OWL6": {"waveCount": 2, "loadTime": 30},
    "OWL7": {"waveCount": 2, "loadTime": 30},
    "OWP5": {"waveCount": 2, "loadTime": 20},
    "OGR1": {"waveCount": 2, "loadTime": 20},
    "OAR2": {"waveCount": 4, "loadTime": 30},
    "OAR5": {"waveCount": 5, "loadTime": 30},
}

# --- Data persistence ---
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)


def get_data_file(section, selected_date=None):
    d = selected_date or date.today().isoformat()
    return os.path.join(DATA_DIR, f"{section}_{d}.json")


def load_data(section, selected_date=None):
    filepath = get_data_file(section, selected_date)
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_data(section, data, selected_date=None):
    filepath = get_data_file(section, selected_date)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# --- Helper functions ---
def get_all_nodes():
    nodes = []
    for mother_ds, node_list in STATION_CONFIG.items():
        for node in node_list:
            nodes.append({"motherDs": mother_ds, "code": node["code"], "dsp": node["dsp"], "key": f"{node['code']}-{node['dsp']}"})
    return nodes


def get_unique_xpts():
    seen = set()
    xpts = []
    for node in get_all_nodes():
        if node["code"] not in seen:
            seen.add(node["code"])
            xpts.append(node["code"])
    return xpts


def calculate_otd(node_code, otd_data):
    config = WAVE_CONFIGS.get(node_code)
    if not config:
        return None
    total = 0
    late = 0
    for idx in range(config["waveCount"]):
        total += int(otd_data.get(f"{node_code}-wave{idx}-total", 0) or 0)
        late += int(otd_data.get(f"{node_code}-wave{idx}-late", 0) or 0)
    if total == 0:
        return None
    return round(((total - late) / total) * 100, 1)


def has_rescue(node_code, otd_data):
    config = WAVE_CONFIGS.get(node_code)
    if not config:
        return False
    for idx in range(config["waveCount"]):
        rescue = int(otd_data.get(f"{node_code}-wave{idx}-rescue", 0) or 0)
        if rescue > 0:
            return True
    return False


def get_total_routes(node_code, otd_data):
    config = WAVE_CONFIGS.get(node_code)
    if not config:
        return 0
    total = 0
    for idx in range(config["waveCount"]):
        total += int(otd_data.get(f"{node_code}-wave{idx}-total", 0) or 0)
    return total


def get_late_routes(node_code, otd_data):
    config = WAVE_CONFIGS.get(node_code)
    if not config:
        return 0
    late = 0
    for idx in range(config["waveCount"]):
        late += int(otd_data.get(f"{node_code}-wave{idx}-late", 0) or 0)
    return late


# --- Custom CSS ---
st.markdown("""
<style>
    .stApp { background-color: #f5f7fa; }
    .metric-card {
        background: white;
        border-radius: 8px;
        padding: 1rem;
        border: 1px solid #d5dbdb;
        text-align: center;
    }
    .metric-value { font-size: 1.8rem; font-weight: 700; }
    .otd-good { color: #067d62; }
    .otd-warning { color: #f0ad4e; }
    .otd-bad { color: #d13212; }
</style>
""", unsafe_allow_html=True)


# --- Sidebar ---
st.sidebar.title("📊 Daily Monitoring XPT")
st.sidebar.caption("EOS Handover Tool")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Répartition", "OTD Tracking", "Handover"] + [f"📁 {ds}" for ds in STATION_CONFIG.keys()],
    label_visibility="collapsed"
)

# --- Load shared data ---
today_str = date.today().isoformat()
otd_data = load_data("otd", today_str)
handover_data = load_data("handover", today_str)


# ============================================================
# DASHBOARD
# ============================================================
if page == "Dashboard":
    st.title("Dashboard")
    st.caption(datetime.now().strftime("%A %d %B %Y"))

    col1, col2, col3 = st.columns(3)
    col1.metric("Mother DS", len(STATION_CONFIG))
    col2.metric("Nodes actifs", len(get_all_nodes()))

    # Global OTD
    total_all = sum(get_total_routes(xpt, otd_data) for xpt in get_unique_xpts())
    late_all = sum(get_late_routes(xpt, otd_data) for xpt in get_unique_xpts())
    global_otd = f"{round(((total_all - late_all) / total_all) * 100, 1)}%" if total_all > 0 else "—"
    col3.metric("OTD Global", global_otd)

    st.subheader("Vue d'ensemble des stations")
    rows = []
    for ds, nodes in STATION_CONFIG.items():
        unique_codes = list(set(n["code"] for n in nodes))
        dsps = ", ".join(n["dsp"] for n in nodes)
        rows.append({"Mother DS": ds, "Nodes": ", ".join(unique_codes), "DSPs": dsps})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# ============================================================
# REPARTITION
# ============================================================
elif page == "Répartition":
    st.title("Répartition du jour")

    selected_date = st.date_input("Date", value=date.today())
    rep_data = load_data("repartition", selected_date.isoformat())

    st.subheader("📁 Import fichier répartition")
    uploaded = st.file_uploader("Upload CSV répartition", type=["csv", "tsv", "txt"], key="rep_upload")
    if uploaded:
        df = pd.read_csv(uploaded, sep=None, engine="python")
        st.success(f"{len(df)} lignes importées")
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Distribution DSP / Nodes")
    rows = []
    for mother_ds, nodes in STATION_CONFIG.items():
        for node in nodes:
            key = f"{node['code']}-{node['dsp']}"
            rows.append({
                "Mother DS": mother_ds,
                "Node": node["code"],
                "DSP": node["dsp"],
                "AM": rep_data.get(f"{key}-am", ""),
                "Hybride": rep_data.get(f"{key}-hybride", ""),
                "PM": rep_data.get(f"{key}-pm", ""),
            })
    df = pd.DataFrame(rows)
    edited_df = st.data_editor(df, use_container_width=True, hide_index=True, key="rep_editor")

    if st.button("💾 Save Répartition", type="primary"):
        new_data = {}
        for _, row in edited_df.iterrows():
            key = f"{row['Node']}-{row['DSP']}"
            new_data[f"{key}-am"] = row["AM"]
            new_data[f"{key}-hybride"] = row["Hybride"]
            new_data[f"{key}-pm"] = row["PM"]
        save_data("repartition", new_data, selected_date.isoformat())
        st.success("✅ Répartition sauvegardée!")


# ============================================================
# OTD TRACKING
# ============================================================
elif page == "OTD Tracking":
    st.title("OTD Tracking")
    st.caption("Suivi des waves et On-Time Departure par node")

    # Upload Planned Departures
    st.subheader("📁 Import Planned Departures (Dive Deep Data)")
    pd_file = st.file_uploader("Upload CSV Dive Deep Data", type=["csv"], key="pd_upload")
    if pd_file:
        df = pd.read_csv(pd_file)
        if "planned_departure" in df.columns and "delivery_station_code" in df.columns:
            grouped = df.groupby(["delivery_station_code", "provider_company_code"])["planned_departure"].apply(
                lambda x: sorted(x.unique().tolist())
            ).to_dict()
            st.success(f"Planned departures importées pour {len(grouped)} combinaisons XPT/DSP")
            st.session_state["planned_departures"] = grouped
        else:
            st.error("Colonnes manquantes: delivery_station_code, planned_departure")

    # Upload DEPART file
    st.subheader("📁 Import DEPART (Total routes)")
    depart_file = st.file_uploader("Upload CSV DEPART", type=["csv"], key="depart_upload")
    if depart_file:
        df = pd.read_csv(depart_file)
        cols = df.columns.tolist()
        # Column B = Dispatch Time (index 1), Column H = Driver (index 7)
        if len(cols) >= 8:
            time_col = cols[1]
            driver_col = cols[7]
            df["_dsp"] = df[driver_col].astype(str).str.replace("DSP:", "", regex=False).str.strip()
            df["_time"] = df[time_col].astype(str).str.strip()

            # Count routes per dispatch time per DSP
            counts = df.groupby(["_dsp", "_time"]).size().reset_index(name="count")

            # For each DSP, sort times and assign to waves
            for dsp_name, group in counts.groupby("_dsp"):
                sorted_group = group.sort_values("_time")
                # Find node for this DSP
                node_code = None
                for nodes in STATION_CONFIG.values():
                    for n in nodes:
                        if n["dsp"].upper() == dsp_name.upper():
                            node_code = n["code"]
                            break
                if node_code:
                    for idx, (_, row) in enumerate(sorted_group.iterrows()):
                        otd_data[f"{node_code}-wave{idx}-total"] = str(row["count"])

            save_data("otd", otd_data, today_str)
            st.success("✅ Fichier DEPART importé — colonnes Total mises à jour")
            st.rerun()

    # OTD Overview
    st.subheader("OTD Overview")
    xpts = get_unique_xpts()
    cols = st.columns(min(len(xpts), 8))
    for i, xpt in enumerate(xpts):
        otd_pct = calculate_otd(xpt, otd_data)
        display = f"{otd_pct}%" if otd_pct is not None else "—"
        cols[i % 8].metric(xpt, display)

    # Detail per node
    st.subheader("Détail par node")
    changed = False

    for xpt in xpts:
        config = WAVE_CONFIGS.get(xpt, {"waveCount": 1, "loadTime": 30})
        otd_pct = calculate_otd(xpt, otd_data)
        otd_display = f"{otd_pct}%" if otd_pct is not None else "—"

        with st.expander(f"**{xpt}** — OTD: {otd_display} — Load time: {config['loadTime']} min"):
            wave_rows = []
            for idx in range(config["waveCount"]):
                wave_rows.append({
                    "Wave": f"Wave {idx + 1}",
                    "Total": int(otd_data.get(f"{xpt}-wave{idx}-total", 0) or 0),
                    "On Time": int(otd_data.get(f"{xpt}-wave{idx}-onTime", 0) or 0),
                    "Late": int(otd_data.get(f"{xpt}-wave{idx}-late", 0) or 0),
                    "Rescue": int(otd_data.get(f"{xpt}-wave{idx}-rescue", 0) or 0),
                    "Issue": otd_data.get(f"{xpt}-wave{idx}-issue", ""),
                })
            wave_df = pd.DataFrame(wave_rows)
            edited = st.data_editor(wave_df, use_container_width=True, hide_index=True, key=f"otd_{xpt}")

            # Check if data changed
            for idx, (_, row) in enumerate(edited.iterrows()):
                for field in ["Total", "On Time", "Late", "Rescue", "Issue"]:
                    key_name = f"{xpt}-wave{idx}-{field.lower().replace(' ', '')}"
                    new_val = str(row[field]) if row[field] else ""
                    if otd_data.get(key_name, "") != new_val:
                        otd_data[key_name] = new_val
                        changed = True

    if st.button("💾 Save OTD Data", type="primary") or changed:
        save_data("otd", otd_data, today_str)
        if not changed:
            st.success("✅ OTD data sauvegardée!")


# ============================================================
# HANDOVER
# ============================================================
elif page == "Handover":
    st.title("Handover")
    st.caption("Scheduling & OTD par node — Données synchronisées depuis OTD Tracking")

    # XPT Filter
    all_xpts = get_unique_xpts()
    selected_xpts = st.multiselect("Filtrer par XPT", all_xpts, default=[], placeholder="Tous les XPT")

    all_nodes = get_all_nodes()
    if selected_xpts:
        filtered_nodes = [n for n in all_nodes if n["code"] in selected_xpts]
    else:
        filtered_nodes = all_nodes

    # Build handover table
    rows = []
    for node in filtered_nodes:
        key = node["key"]
        node_data = handover_data.get(key, {})
        otd_pct = calculate_otd(node["code"], otd_data)
        otd_display = f"{otd_pct}%" if otd_pct is not None else "—"

        rows.append({
            "XPT": node["code"],
            "DSP": node["dsp"],
            "Extra/Emer": int(node_data.get("extraEmer", 0) or 0),
            "ROTF": int(node_data.get("rotf", 0) or 0),
            "Rem. Cart": int(node_data.get("remainingCart", 0) or 0),
            "Add Truck": node_data.get("addTruck", ""),
            "CMR": bool(node_data.get("cmrCheck", False)),
            "Scheduling": node_data.get("scheduling", ""),
            "OTD %": otd_display,
            "OTD Bridge": node_data.get("otdBridge", ""),
            "Volume at Risk": node_data.get("volumeAtRisk", ""),
            "DEA": node_data.get("dea", ""),
            "Highlights": node_data.get("highlights", ""),
            "Lowlights": node_data.get("lowlights", ""),
        })

    df = pd.DataFrame(rows)
    edited_df = st.data_editor(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "OTD %": st.column_config.TextColumn(disabled=True),
            "Scheduling": st.column_config.SelectboxColumn(options=["", "On time", "Late"]),
            "CMR": st.column_config.CheckboxColumn(),
            "Extra/Emer": st.column_config.NumberColumn(min_value=0, max_value=99),
            "ROTF": st.column_config.NumberColumn(min_value=0, max_value=99),
            "Rem. Cart": st.column_config.NumberColumn(min_value=0, max_value=99),
            "Volume at Risk": st.column_config.TextColumn(help="Truck No show/Truck Breakdown/Truck Capacity issue/Late truck"),
        },
        key="handover_editor"
    )

    if st.button("💾 Save Handover", type="primary"):
        for i, node in enumerate(filtered_nodes):
            key = node["key"]
            row = edited_df.iloc[i]
            handover_data[key] = {
                "extraEmer": str(row["Extra/Emer"]),
                "rotf": str(row["ROTF"]),
                "remainingCart": str(row["Rem. Cart"]),
                "addTruck": row["Add Truck"],
                "cmrCheck": bool(row["CMR"]),
                "scheduling": row["Scheduling"],
                "otdBridge": row["OTD Bridge"],
                "volumeAtRisk": row["Volume at Risk"],
                "dea": row["DEA"],
                "highlights": row["Highlights"],
                "lowlights": row["Lowlights"],
            }
        save_data("handover", handover_data, today_str)
        st.success("✅ Handover sauvegardé!")

    # T3 Templates
    st.subheader("T3 — Templates")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.text_area("OTD Template", placeholder="OTD: X% - X impacted routes\nRC1: [Reason] - X routes", key="t3_otd")
    with col2:
        st.text_area("Volume at Risk Template", placeholder="VRID: XXXXX\nArrival at DS: HH:MM (PvA)", key="t3_vol")
    with col3:
        st.text_area("DEA Template", placeholder="DEA: X colis at risk\nRoute X - X parcels due to [Reason]", key="t3_dea")


# ============================================================
# MOTHER DS PAGES
# ============================================================
else:
    # Extract station name from page
    station = page.replace("📁 ", "")
    config = STATION_CONFIG.get(station, [])

    st.title(f"🏢 {station}")
    st.caption(f"Date: {date.today().strftime('%d/%m/%Y')} — Shift: AM / PM")

    unique_nodes = []
    seen = set()
    for n in config:
        if n["code"] not in seen:
            seen.add(n["code"])
            unique_nodes.append(n)

    # Highlights / Lowlights
    station_data = load_data(f"station_{station}", today_str)
    col1, col2 = st.columns(2)
    with col1:
        highlights = st.text_area("Highlights", value=station_data.get("highlights", ""), key=f"{station}_hl")
    with col2:
        lowlights = st.text_area("Lowlights", value=station_data.get("lowlights", ""), key=f"{station}_ll")

    # DEA Analysis
    st.subheader("DEA Analysis")
    dea_rows = []
    for n in config:
        key = f"{n['code']}-{n['dsp']}"
        node_handover = handover_data.get(key, {})
        dea_rows.append({
            "Node": n["code"],
            "DSP": n["dsp"],
            "DEA": node_handover.get("dea", "—"),
        })
    st.dataframe(pd.DataFrame(dea_rows), use_container_width=True, hide_index=True)

    # OTD | ROTF | XPT CART | SUI
    st.subheader("OTD | ROTF | XPT CART | SUI")
    otd_rows = []
    for n in unique_nodes:
        key = f"{n['code']}-{n['dsp']}"
        node_handover = handover_data.get(key, {})
        total = get_total_routes(n["code"], otd_data)
        late = get_late_routes(n["code"], otd_data)
        otd_pct = calculate_otd(n["code"], otd_data)
        otd_display = f"{otd_pct}%" if otd_pct is not None else "—"
        rescue = "Yes" if has_rescue(n["code"], otd_data) else "No"
        scheduling = node_handover.get("scheduling", "—")

        otd_rows.append({
            "Node": n["code"],
            "Total routes": total or "—",
            "Late": late or "—",
            "Rescue block": rescue,
            "% OTD": otd_display,
            "ROTF": node_handover.get("rotf", "—"),
            "Remaining Cart": node_handover.get("remainingCart", "—"),
            "RCC": scheduling,
        })
    st.dataframe(pd.DataFrame(otd_rows), use_container_width=True, hide_index=True)

    # OTD Bridge comments
    for n in unique_nodes:
        key = f"{n['code']}-{n['dsp']}"
        node_handover = handover_data.get(key, {})
        bridge = node_handover.get("otdBridge", "")
        if bridge:
            st.info(f"**Commentaire {n['code']}:** {bridge}")

    # On Road Performance
    st.subheader("On Road Performance")
    orp_rows = []
    for n in config:
        orp_rows.append({
            "Station": n["code"],
            "DSP": n["dsp"],
            "Total": "", "Delivered": "", "Out On Road": "", "Returns": "",
            "Completed": "", "CU": "", "BC": "", "UTA": "",
            "UTL": "", "NDD": "", "NOV": "", "Rejected": "",
        })
    orp_df = pd.DataFrame(orp_rows)
    st.data_editor(orp_df, use_container_width=True, hide_index=True, key=f"{station}_orp")

    # Drill Down
    st.subheader("Drill Down")
    dd_rows = [{"": rc, **{n["code"]: "" for n in unique_nodes}} for rc in ["RC1", "RC2", "RC3"]]
    st.data_editor(pd.DataFrame(dd_rows), use_container_width=True, hide_index=True, key=f"{station}_dd")

    # SIMs/TTs
    st.subheader("SIMs / TTs créés")
    sim_df = pd.DataFrame([{"Subject": "", "Link": ""} for _ in range(3)])
    st.data_editor(sim_df, use_container_width=True, hide_index=True, key=f"{station}_sims")

    # Save station data
    if st.button("💾 Save", type="primary", key=f"{station}_save"):
        station_data["highlights"] = highlights
        station_data["lowlights"] = lowlights
        save_data(f"station_{station}", station_data, today_str)
        st.success("✅ Sauvegardé!")
