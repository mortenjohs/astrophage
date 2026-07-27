import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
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
max_jump_ly = st.sidebar.slider("Max Jump Distance (lightyears)", 1.0, 20.0, 8.0, step=0.1)

# Load data
@st.cache_data
def get_data(radius):
    return load_and_filter_data('hygdata.csv', radius)

df = get_data(radius_pc)
coords = df[['x', 'y', 'z']].values

# Star selection names
def get_name(row):
    hd = int(row['hd']) if not pd.isna(row['hd']) else -1
    if hd == 10700:
        return "Tau Ceti"
    if hd == 22049:
        return "Epsilon Eridani"
    if hd == 26965:
        return "40 Eridani"
    if not pd.isna(row['proper']) and row['proper'] != '':
        return row['proper']
    return f"HD {hd}" if hd != -1 else f"Star {row['id']}"

df['display_name'] = [get_name(row) for _, row in df.iterrows()]
star_options = df['display_name'].tolist()

default_start_idx = 0
tau_search = df[df['hd'] == 10700]
if not tau_search.empty:
    default_start_idx = df.index.get_loc(tau_search.index[0])

default_target_idx = 0
sol_search = df[df['proper'] == 'Sol']
if not sol_search.empty:
    default_target_idx = df.index.get_loc(sol_search.index[0])

start_star_name = st.sidebar.selectbox("Start Star (Origin)", star_options, index=default_start_idx)
start_idx = star_options.index(start_star_name)

target_star_name = st.sidebar.selectbox("Target Star (Destination)", star_options, index=default_target_idx)
target_idx = star_options.index(target_star_name)

# Simulation Core
@st.cache_data
def get_simulation(radius, jump, start):
    return run_simulation(df, jump, start)

node_to_arrival_year, parent_map = get_simulation(radius_pc, max_jump_ly, start_idx)
max_time = max(node_to_arrival_year.values()) if node_to_arrival_year else 100.0

# Sidebar - Playback Controls
st.sidebar.header("Playback Settings")
anim_mode = st.sidebar.radio(
    "Playback Engine", 
    ["Client-Side GPU (60 FPS, Zero Flicker)", "Server Fragment"], 
    index=0
)
play_speed = st.sidebar.slider("Playback Speed", 0.5, 10.0, 2.0)

# Pre-calculate numpy arrival array for fast vector masking
arrival_years = np.array([node_to_arrival_year.get(i, float('inf')) for i in range(len(df))])

# Pre-calculate parent-child edge arrays for fast geometry generation
edge_children = np.array(list(parent_map.keys()), dtype=int)
edge_parents = np.array(list(parent_map.values()), dtype=int)
if len(edge_children) > 0:
    edge_arrivals = arrival_years[edge_children]
    edge_departures = arrival_years[edge_parents]
else:
    edge_arrivals = np.array([])
    edge_departures = np.array([])

target_pos = target_idx
target_arrival = node_to_arrival_year.get(target_pos, float('inf')) if target_pos != -1 else float('inf')

if anim_mode == "Client-Side GPU (60 FPS, Zero Flicker)":
    st.caption("✨ **Client-Side GPU Engine:** Runs 100% in browser WebGL at 60 FPS with zero flicker and zero server round-trips.")
    
    num_frames = 50
    time_steps = np.linspace(0, max_time, num_frames)
    
    def make_plot_for_year(current_y):
        reached_mask = arrival_years <= current_y
        uninfected_mask = ~reached_mask
        
        t0 = go.Scatter3d(
            x=coords[uninfected_mask, 0], y=coords[uninfected_mask, 1], z=coords[uninfected_mask, 2],
            mode='markers',
            marker=dict(
                size=df['base_size'].values[uninfected_mask],
                color=df['rgb_str'].values[uninfected_mask],
                opacity=0.2
            ),
            name="Uninfected", hovertext=df['display_name'].values[uninfected_mask]
        )
        
        t1 = go.Scatter3d(
            x=coords[reached_mask, 0], y=coords[reached_mask, 1], z=coords[reached_mask, 2],
            mode='markers',
            marker=dict(
                size=df['base_size'].values[reached_mask] * 1.5,
                color=df['inf_rgb_str'].values[reached_mask],
                opacity=0.8,
                line=dict(color='orange', width=1)
            ),
            name="Infected", hovertext=df['display_name'].values[reached_mask]
        )
        
        if target_pos != -1:
            is_reached = target_arrival <= current_y
            t2 = go.Scatter3d(
                x=[coords[target_pos, 0]], y=[coords[target_pos, 1]], z=[coords[target_pos, 2]],
                mode='markers',
                marker=dict(size=8, color='yellow' if is_reached else 'cyan', symbol='diamond', line=dict(color='white', width=1.5)),
                name=f"{target_star_name} ({'Reached ' + str(int(target_arrival)) + 'y' if is_reached else 'Target'})"
            )
        else:
            t2 = go.Scatter3d(x=[], y=[], z=[], mode='markers', name="Target")

        edge_x, edge_y, edge_z = [], [], []
        active_x, active_y, active_z = [], [], []
        
        if len(edge_children) > 0:
            completed_mask = current_y >= edge_arrivals
            active_mask = (edge_departures <= current_y) & (current_y < edge_arrivals)
            
            for p, c in zip(edge_parents[completed_mask], edge_children[completed_mask]):
                edge_x.extend([coords[p, 0], coords[c, 0], None])
                edge_y.extend([coords[p, 1], coords[c, 1], None])
                edge_z.extend([coords[p, 2], coords[c, 2], None])
                
            for p, c, dep, arr in zip(edge_parents[active_mask], edge_children[active_mask], edge_departures[active_mask], edge_arrivals[active_mask]):
                t = (current_y - dep) / (arr - dep) if arr > dep else 1.0
                curr_pos = coords[p] + t * (coords[c] - coords[p])
                active_x.extend([coords[p, 0], curr_pos[0], None])
                active_y.extend([coords[p, 1], curr_pos[1], None])
                active_z.extend([coords[p, 2], curr_pos[2], None])

        t3 = go.Scatter3d(x=edge_x, y=edge_y, z=edge_z, mode='lines', line=dict(color='red', width=2), name="Paths", opacity=0.5)
        t4 = go.Scatter3d(x=active_x, y=active_y, z=active_z, mode='lines', line=dict(color='yellow', width=3), name="Active", opacity=0.9)
        
        return [t0, t1, t2, t3, t4]

    initial_traces = make_plot_for_year(0.0)
    fig = go.Figure(data=initial_traces)

    frames = []
    slider_steps = []
    frame_duration = int(100 / play_speed)
    for step_idx, step_year in enumerate(time_steps):
        frame_traces = make_plot_for_year(step_year)
        frame_name = f"frame_{step_idx}"
        frames.append(go.Frame(data=frame_traces, name=frame_name))
        
        slider_steps.append({
            "args": [[frame_name], {"frame": {"duration": frame_duration, "redraw": True}, "mode": "immediate", "transition": {"duration": 0}}],
            "label": f"{step_year:.0f}y",
            "method": "animate"
        })

    fig.frames = frames
    fig.update_layout(
        scene=dict(xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False), bgcolor='black'),
        margin=dict(l=0, r=0, b=0, t=0), paper_bgcolor='black', font_color='white',
        uirevision=f"sim_{radius_pc}_{max_jump_ly}_{start_idx}", height=700,
        updatemenus=[{
            "type": "buttons",
            "showactive": False,
            "x": 0.05, "y": 0.05,
            "xanchor": "left", "yanchor": "bottom",
            "pad": {"t": 0, "r": 10},
            "buttons": [
                {
                    "label": "▶️ Play",
                    "method": "animate",
                    "args": [None, {"frame": {"duration": frame_duration, "redraw": True}, "fromcurrent": True, "transition": {"duration": 0}}]
                },
                {
                    "label": "⏸️ Pause",
                    "method": "animate",
                    "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate", "transition": {"duration": 0}}]
                }
            ]
        }],
        sliders=[{
            "active": 0,
            "yanchor": "top", "xanchor": "left",
            "currentvalue": {"font": {"size": 16, "color": "yellow"}, "prefix": "Year: ", "visible": True, "xanchor": "right"},
            "pad": {"b": 10, "t": 50},
            "len": 0.9, "x": 0.05, "y": 0,
            "steps": slider_steps
        }]
    )
    
    st.plotly_chart(fig, width='stretch', key="gpu_viz_chart", config={"responsive": True, "displayModeBar": False})

else:
    # Server Fragment Mode with decoupled controls
    col1, col2, col3 = st.columns([6, 1, 1])
    with col1:
        selected_year = st.slider(
            "Current Year", 0.0, float(max_time), 
            value=float(st.session_state.current_year), 
            step=0.1, label_visibility="collapsed",
            key="slider_control"
        )
        if not st.session_state.playing:
            st.session_state.current_year = selected_year
            
    with col2:
        play_btn = st.button("⏹️" if st.session_state.playing else "▶️", width="stretch", key="play_btn")
        if play_btn:
            st.session_state.playing = not st.session_state.playing
            st.rerun()
            
    with col3:
        reset_btn = st.button("🔄", width="stretch", key="reset_btn")
        if reset_btn:
            st.session_state.current_year = 0.0
            st.session_state.playing = False
            st.rerun()

    @st.fragment(run_every=0.1 if st.session_state.playing else None)
    def render_plot_fragment():
        if st.session_state.playing:
            if st.session_state.current_year < max_time:
                st.session_state.current_year += (max_time / 100.0) * (play_speed / 2.0)
            else:
                st.session_state.playing = False
                st.session_state.current_year = max_time

        current_y = st.session_state.current_year
        reached_mask = arrival_years <= current_y
        uninfected_mask = ~reached_mask
        
        infected_count = np.sum(reached_mask)
        
        t0 = go.Scatter3d(
            x=coords[uninfected_mask, 0], y=coords[uninfected_mask, 1], z=coords[uninfected_mask, 2],
            mode='markers',
            marker=dict(
                size=df['base_size'].values[uninfected_mask],
                color=df['rgb_str'].values[uninfected_mask],
                opacity=0.15
            ),
            name="Uninfected", hovertext=df['display_name'].values[uninfected_mask]
        )

        t1 = go.Scatter3d(
            x=coords[reached_mask, 0], y=coords[reached_mask, 1], z=coords[reached_mask, 2],
            mode='markers',
            marker=dict(
                size=df['base_size'].values[reached_mask] * 1.5,
                color=df['inf_rgb_str'].values[reached_mask],
                opacity=0.8, line=dict(color='orange', width=1)
            ),
            name="Infected", hovertext=df['display_name'].values[reached_mask]
        )

        if target_pos != -1:
            is_reached = target_arrival <= current_y
            t2 = go.Scatter3d(
                x=[coords[target_pos, 0]], y=[coords[target_pos, 1]], z=[coords[target_pos, 2]],
                mode='markers',
                marker=dict(size=8, color='yellow' if is_reached else 'cyan', symbol='diamond', line=dict(color='white', width=1.5)),
                name=f"{target_star_name} ({'Reached ' + str(int(target_arrival)) + 'y' if is_reached else 'Target'})"
            )
        else:
            t2 = go.Scatter3d(x=[], y=[], z=[], mode='markers', name="Target")

        edge_x, edge_y, edge_z = [], [], []
        active_x, active_y, active_z = [], [], []

        if len(edge_children) > 0:
            completed_mask = current_y >= edge_arrivals
            active_mask = (edge_departures <= current_y) & (current_y < edge_arrivals)
            
            for p, c in zip(edge_parents[completed_mask], edge_children[completed_mask]):
                edge_x.extend([coords[p, 0], coords[c, 0], None])
                edge_y.extend([coords[p, 1], coords[c, 1], None])
                edge_z.extend([coords[p, 2], coords[c, 2], None])
                
            for p, c, dep, arr in zip(edge_parents[active_mask], edge_children[active_mask], edge_departures[active_mask], edge_arrivals[active_mask]):
                t = (current_y - dep) / (arr - dep) if arr > dep else 1.0
                curr_pos = coords[p] + t * (coords[c] - coords[p])
                active_x.extend([coords[p, 0], curr_pos[0], None])
                active_y.extend([coords[p, 1], curr_pos[1], None])
                active_z.extend([coords[p, 2], curr_pos[2], None])

        t3 = go.Scatter3d(x=edge_x, y=edge_y, z=edge_z, mode='lines', line=dict(color='red', width=2), name="Paths", opacity=0.5)
        t4 = go.Scatter3d(x=active_x, y=active_y, z=active_z, mode='lines', line=dict(color='yellow', width=3), name="Active", opacity=0.9)

        fig = go.Figure(data=[t0, t1, t2, t3, t4])
        fig.update_layout(
            scene=dict(xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False), bgcolor='black'),
            margin=dict(l=0, r=0, b=0, t=0), paper_bgcolor='black', font_color='white',
            uirevision=f"sim_{radius_pc}_{max_jump_ly}_{start_idx}", height=700
        )

        st.plotly_chart(fig, width='stretch', key="server_viz_chart", config={"responsive": True, "displayModeBar": False})

        with st.container(border=True):
            st.markdown(f"**Year {current_y:.1f}** / {max_time:.1f} | **{infected_count}** of {len(df)} stars infected")
            if target_pos != -1 and current_y >= target_arrival:
                st.success(f"✅ **{target_star_name.upper()} REACHED AT YEAR {int(target_arrival)}!**")

    render_plot_fragment()
