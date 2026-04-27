import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import time
from core import load_and_filter_data, run_simulation

st.set_page_config(page_title="Astrophage Spread Interactive", layout="wide")

# Initialize session state
if "current_year" not in st.session_state:
    st.session_state.current_year = 0.0
if "playing" not in st.session_state:
    st.session_state.playing = False

st.title("🌌 Astrophage Spread Interactive Visualization")

# Sidebar - Static Parameters (Changing these triggers full rerun)
st.sidebar.header("Simulation Parameters")
radius_pc = st.sidebar.slider("Star Map Radius (parsecs)", 5, 100, 30)
max_jump_ly = st.sidebar.slider("Max Jump Distance (lightyears)", 1.0, 20.0, 8.0)

# Load data
@st.cache_data
def get_data(radius):
    return load_and_filter_data('hygdata.csv', radius)

df = get_data(radius_pc)
coords = df[['x', 'y', 'z']].values

# Star selection names
def get_name(row):
    if not pd.isna(row['proper']) and row['proper'] != '':
        return row['proper']
    if row['hd'] == 10700:
        return "Tau Ceti"
    return f"HD {int(row['hd'])}" if not pd.isna(row['hd']) else f"Star {row['id']}"

df['display_name'] = [get_name(row) for _, row in df.iterrows()]
star_options = df['display_name'].tolist()

default_start_idx = 0
tau_ceti_search = df[df['hd'] == 10700]
if not tau_ceti_search.empty:
    default_start_idx = df.index.get_loc(tau_ceti_search.index[0])
else:
    sol_search = df[df['proper'] == 'Sol']
    if not sol_search.empty:
        default_start_idx = df.index.get_loc(sol_search.index[0])

start_star_name = st.sidebar.selectbox("Start Star", star_options, index=default_start_idx)
start_idx = star_options.index(start_star_name)

# Simulation Core
@st.cache_data
def get_simulation(radius, jump, start):
    return run_simulation(df, jump, start)

node_to_arrival_year, parent_map = get_simulation(radius_pc, max_jump_ly, start_idx)
max_time = max(node_to_arrival_year.values()) if node_to_arrival_year else 100.0

# Sidebar - Playback Controls
st.sidebar.header("Playback Settings")
play_speed = st.sidebar.slider("Playback Speed", 0.5, 10.0, 2.0)

# We use a fragment to isolate the visualization and the time loop
# This prevents the sidebar and data loading from being re-processed every "frame"
@st.fragment(run_every=0.1 if st.session_state.playing else None)
def visualization_fragment():
    # Update time if playing
    if st.session_state.playing:
        if st.session_state.current_year < max_time:
            st.session_state.current_year += (max_time / 100.0) * (play_speed / 2.0)
        else:
            st.session_state.playing = False
            st.session_state.current_year = max_time

    # UI Controls inside fragment
    col1, col2, col3 = st.columns([6, 1, 1])
    with col1:
        st.session_state.current_year = st.slider("Current Year", 0.0, float(max_time), 
                                                value=float(st.session_state.current_year), 
                                                step=0.1, label_visibility="collapsed")
    with col2:
        if st.button("⏹️" if st.session_state.playing else "▶️", use_container_width=True):
            st.session_state.playing = not st.session_state.playing
            st.rerun()
    with col3:
        if st.button("🔄", use_container_width=True):
            st.session_state.current_year = 0.0
            st.session_state.playing = False
            st.rerun()

    # Build Visualization
    fig = go.Figure()
    
    current_y = st.session_state.current_year
    reached_mask = np.array([node_to_arrival_year.get(i, float('inf')) <= current_y for i in range(len(df))])
    uninfected_df = df[~reached_mask]
    infected_df = df[reached_mask]

    # Trace 0: Uninfected
    fig.add_trace(go.Scatter3d(
        x=uninfected_df['x'], y=uninfected_df['y'], z=uninfected_df['z'],
        mode='markers',
        marker=dict(
            size=uninfected_df['base_size'],
            color=['rgb({},{},{})'.format(int(r*255), int(g*255), int(b*255)) for r, g, b in uninfected_df['rgb']],
            opacity=0.15
        ),
        name="Uninfected", hovertext=uninfected_df['display_name']
    ))

    # Trace 1: Infected
    inf_x, inf_y, inf_z, inf_colors, inf_sizes = [], [], [], [], []
    if not infected_df.empty:
        inf_x, inf_y, inf_z = infected_df['x'], infected_df['y'], infected_df['z']
        inf_rgbs = np.array(infected_df['rgb'].tolist())
        inf_rgbs_blend = (inf_rgbs + [1.0, 1.0, 0.0]) / 2.0
        inf_colors = ['rgb({},{},{})'.format(int(r*255), int(g*255), int(b*255)) for r, g, b in inf_rgbs_blend]
        inf_sizes = infected_df['base_size'] * 1.5

    fig.add_trace(go.Scatter3d(
        x=inf_x, y=inf_y, z=inf_z, mode='markers',
        marker=dict(size=inf_sizes, color=inf_colors, opacity=0.8, line=dict(color='orange', width=1)),
        name="Infected", hovertext=infected_df['display_name'] if not infected_df.empty else []
    ))

    # Trace 2: Sol
    sol_matches = df[df['proper'] == 'Sol']
    if not sol_matches.empty:
        sol_pos = df.index.get_loc(sol_matches.index[0])
        sol_arrival = node_to_arrival_year.get(sol_pos, float('inf'))
        is_reached = sol_arrival <= current_y
        fig.add_trace(go.Scatter3d(
            x=[sol_matches.iloc[0]['x']], y=[sol_matches.iloc[0]['y']], z=[sol_matches.iloc[0]['z']],
            mode='markers',
            marker=dict(size=15, color='yellow' if is_reached else 'cyan', symbol='diamond', line=dict(color='white', width=2)),
            name=f"Sol (Reached {int(sol_arrival)}y)" if sol_arrival != float('inf') else "Sol"
        ))
    else:
        fig.add_trace(go.Scatter3d(x=[], y=[], z=[], mode='markers', name="Sol (Out of Range)"))

    # Trace 3 & 4: Edges
    edge_x, edge_y, edge_z = [], [], []
    active_x, active_y, active_z = [], [], []

    for child, p in parent_map.items():
        arrival = node_to_arrival_year[child]
        departure = node_to_arrival_year[p]
        if current_y >= arrival:
            edge_x.extend([coords[p, 0], coords[child, 0], None])
            edge_y.extend([coords[p, 1], coords[child, 1], None])
            edge_z.extend([coords[p, 2], coords[child, 2], None])
        elif departure <= current_y < arrival:
            t = (current_y - departure) / (arrival - departure)
            current_pos = coords[p] + t * (coords[child] - coords[p])
            active_x.extend([coords[p, 0], current_pos[0], None])
            active_y.extend([coords[p, 1], current_pos[1], None])
            active_z.extend([coords[p, 2], current_pos[2], None])

    fig.add_trace(go.Scatter3d(x=edge_x, y=edge_y, z=edge_z, mode='lines', line=dict(color='red', width=2), name="Paths", opacity=0.5))
    fig.add_trace(go.Scatter3d(x=active_x, y=active_y, z=active_z, mode='lines', line=dict(color='yellow', width=3), name="Active", opacity=0.9))

    fig.update_layout(
        scene=dict(xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False), bgcolor='black'),
        margin=dict(l=0, r=0, b=0, t=0), paper_bgcolor='black', font_color='white',
        uirevision='constant', height=700
    )

    st.plotly_chart(fig, width='stretch', key="viz_chart")
    
    # Stats Display
    st.write(f"**Year {current_y:.1f}** | {len(infected_df)} stars infected")
    if not sol_matches.empty:
        sol_time = node_to_arrival_year.get(sol_pos, float('inf'))
        if current_y >= sol_time:
            st.success(f"✅ **SOL REACHED AT YEAR {int(sol_time)}!**")

# Run the visualization fragment
visualization_fragment()
