import streamlit as st
import fastf1
import pandas as pd
import plotly.express as px
from pathlib import Path

# ------------------ Cache setup ------------------
CACHE_DIR = Path("fastf1_cache")
CACHE_DIR.mkdir(exist_ok=True)
fastf1.Cache.enable_cache(CACHE_DIR)

# ------------------ App Layout ------------------
st.set_page_config(page_title="F1 Data Dump & Explorer", layout="wide")
st.title("🏎️ F1 Data Dump & Explorer (Optimized)")

# ------------------ Session Selector ------------------
st.sidebar.header("Select Session")
year = st.sidebar.selectbox("Year", list(range(2010, 2025)))
gp_name = st.sidebar.selectbox("Grand Prix", ["Monaco", "Silverstone", "Spa", "Monza"])
session_type = st.sidebar.selectbox("Session", ["FP1", "FP2", "FP3", "Qualifying", "Race"])

# ------------------ Session Load & Cache ------------------
if 'session_loaded' not in st.session_state:
    st.session_state.session_loaded = False

@st.cache_data(show_spinner=False)
def load_session(year, gp, sess_type):
    session = fastf1.get_session(year, gp, sess_type)
    session.load()
    return session

if st.sidebar.button("Load Session"):
    with st.spinner("Loading session..."):
        st.session_state.session = load_session(year, gp_name, session_type)
        st.session_state.session_loaded = True
    st.success(f"✅ {gp_name} {session_type} {year} loaded!")

# ------------------ Tabs ------------------
tabs = st.tabs([
    "Session Info", "Drivers", "Lap Data", "Telemetry",
    "Sector Times", "Tyres & Pits", "Race Control", "Export"
])

# Shortcut
def session_ready():
    return st.session_state.session_loaded

# ------------------ 1. Session Info ------------------
with tabs[0]:
    st.subheader("Session Information")
    if session_ready():
        session = st.session_state.session
        # Weather
        weather = getattr(session, 'weather_data', None)
        if weather is not None and not weather.empty:
            weather_str = f"{weather['AirTemp'].iloc[0]}°C, {weather['Humidity'].iloc[0]}% Humidity"
        else:
            weather_str = "No weather data"
        info = {
            "Circuit": session.event['EventName'],
            "Country": session.event['Country'],
            "Session Type": session.name,
            "Date": session.date.strftime("%Y-%m-%d"),
            "Weather": weather_str
        }
        st.table(pd.DataFrame(info.items(), columns=["Property", "Value"]))
    else:
        st.info("Load a session first.")

# ------------------ 2. Drivers ------------------
with tabs[1]:
    st.subheader("Drivers")
    if session_ready():
        session = st.session_state.session
        df = session.results
        desired_cols = ['Abbreviation', 'FullName', 'Team', 'CarNumber']
        available_cols = [col for col in desired_cols if col in df.columns]
        drivers_df = df[available_cols].rename(columns={
            'Abbreviation': 'Code',
            'FullName': 'Driver',
            'CarNumber': 'Car #'
        })
        st.dataframe(drivers_df)
    else:
        st.info("Load a session first.")

# ------------------ 3. Lap Data ------------------
with tabs[2]:
    st.subheader("Lap Data")
    if session_ready():
        session = st.session_state.session
        laps = session.laps
        cols_to_show = ['Driver','LapNumber','LapTime','Sector1Time','Sector2Time','Sector3Time','Compound','PitIn','PitOut']
        available_cols = [c for c in cols_to_show if c in laps.columns]
        laps_display = laps[available_cols].copy()
        # Optional: show top N rows
        st.dataframe(laps_display.head(200))
    else:
        st.info("Load a session first.")

# ------------------ 4. Telemetry ------------------
with tabs[3]:
    st.subheader("Telemetry")
    if session_ready():
        session = st.session_state.session
        driver_list = session.laps['Driver'].unique()
        selected_driver = st.selectbox("Select Driver for Telemetry", driver_list)
        if selected_driver:
            driver_laps = session.laps.pick_driver(selected_driver)
            fastest_lap = driver_laps.pick_fastest()
            telemetry = fastest_lap.get_car_data().add_distance()
            telemetry_sample = telemetry.iloc[::10]  # downsample
            fig = px.line(telemetry_sample, x='Distance', y='Speed', title=f"{selected_driver} Speed vs Distance")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Load a session first.")

# ------------------ 5. Sector Times ------------------
with tabs[4]:
    st.subheader("Sector Times")
    if session_ready():
        session = st.session_state.session
        laps = session.laps
        sector_cols = ['Driver','LapNumber','Sector1Time','Sector2Time','Sector3Time']
        available_cols = [c for c in sector_cols if c in laps.columns]
        sector_df = laps[available_cols].copy()
        st.dataframe(sector_df.head(200))
    else:
        st.info("Load a session first.")

# ------------------ 6. Tyres & Pits ------------------
with tabs[5]:
    st.subheader("Tyres & Pit Stops")
    if session_ready():
        session = st.session_state.session
        laps = session.laps
        tyre_cols = ['Driver','LapNumber','Compound','PitIn','PitOut']
        available_cols = [c for c in tyre_cols if c in laps.columns]
        tyres_df = laps[available_cols].copy()
        st.dataframe(tyres_df.head(200))

        if 'Compound' in tyres_df.columns:
            if 'PitIn' in tyres_df.columns:
                fig = px.scatter(tyres_df, x='LapNumber', y='Driver', color='Compound', symbol='PitIn', title="Tyre Compound & Pit Stops")
            else:
                fig = px.scatter(tyres_df, x='LapNumber', y='Driver', color='Compound', title="Tyre Compound")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Load a session first.")

# ------------------ 7. Race Control ------------------
with tabs[6]:
    st.subheader("Race Control / Incidents")
    if session_ready():
        session = st.session_state.session
        try:
            events_df = pd.DataFrame(session.events)
            st.dataframe(events_df)
        except:
            st.info("No race control events available.")
    else:
        st.info("Load a session first.")

# ------------------ 8. Export ------------------
with tabs[7]:
    st.subheader("Export Data")
    if session_ready():
        if 'laps_display' in locals():
            st.download_button("Download Lap Data", data=laps_display.to_csv(index=False), file_name="lap_data.csv")
        if 'telemetry' in locals():
            st.download_button("Download Telemetry", data=telemetry.to_csv(index=False), file_name="telemetry.csv")
        if 'sector_df' in locals():
            st.download_button("Download Sector Times", data=sector_df.to_csv(index=False), file_name="sector_times.csv")
        if 'tyres_df' in locals():
            st.download_button("Download Tyres & Pits", data=tyres_df.to_csv(index=False), file_name="tyres_pits.csv")
    else:
        st.info("Load a session first.")
