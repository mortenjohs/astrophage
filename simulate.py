import pandas as pd
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from scipy.spatial import cKDTree
import os
import sys
from datetime import datetime
from tqdm import tqdm
from core import load_and_filter_data, run_simulation, PC_TO_LY

# Parameters
MAX_JUMP_LY = 8.0
YEARS_PER_JUMP = 8.0 # Each jump represents 8 years
LOCAL_RADIUS_PC = 50.0 
START_ZOOM_FACTOR = 0.04
END_ZOOM_FACTOR = 0.50
UNINFECTED_STAR_SIZE_MULT = 2.0
INFECTED_STAR_SIZE_MULT = 3.0
UNINFECTED_STAR_ALPHA = 0.4
INFECTED_STAR_ALPHA = 1.0
CSV_PATH = 'hygdata.csv'
TARGET_YEARS = 200
DURATION_SECONDS = 300
FPS = 30

# Generate filename with timestamp
TIMESTAMP = datetime.now().strftime("%Y%m%d-%H%M")
BASE_NAME = f"astrophage_spread_{TARGET_YEARS}_{DURATION_SECONDS}s_{TIMESTAMP}"
OUTPUT_FILE = f"{BASE_NAME}.mp4"
PARAM_FILE = f"{BASE_NAME}.md"

def log_parameters():
    params = f"""# Astrophage Simulation Parameters
- Timestamp: {TIMESTAMP}
- Max Jump: {MAX_JUMP_LY} ly
- Local Radius: {LOCAL_RADIUS_PC} pc
- Start Zoom: {START_ZOOM_FACTOR}
- End Zoom: {END_ZOOM_FACTOR}
- Target Years: {TARGET_YEARS}
- Duration: {DURATION_SECONDS} s
- FPS: {FPS}
"""
    with open(PARAM_FILE, "w") as f:
        f.write(params)
    print(f"Parameters logged to {PARAM_FILE}")

def main():
    log_parameters()
    is_test = len(sys.argv) > 1 and sys.argv[1] == "test"
    
    print(f"Loading data from {CSV_PATH}...")
    df = load_and_filter_data(CSV_PATH, LOCAL_RADIUS_PC)
    coords = df[['x', 'y', 'z']].values
    
    # Find Tau Ceti by HD number (10700)
    tau_ceti_matches = df[df['hd'] == 10700]
    if not tau_ceti_matches.empty:
        start_idx = df.index.get_loc(tau_ceti_matches.index[0])
    else:
        # Fallback to Sol or first star
        sol_matches = df[df['proper'] == 'Sol']
        if not sol_matches.empty:
            start_idx = df.index.get_loc(sol_matches.index[0])
        else:
            start_idx = 0

    start_star_name = df.iloc[start_idx]['proper']
    if pd.isna(start_star_name) or start_star_name == "":
        if df.iloc[start_idx]['hd'] == 10700:
            start_star_name = "Tau Ceti"
        else:
            start_star_name = f"Star {df.iloc[start_idx]['id']}"
    
    print(f"Starting spread from {start_star_name}...")
    
    sol_matches = df[df['proper'] == 'Sol']
    sol_pos = -1
    sol_coords = [0, 0, 0]
    if not sol_matches.empty:
        sol_pos = df.index.get_loc(sol_matches.index[0])
        sol_coords = coords[sol_pos]
    
    node_to_arrival_year, parent_map = run_simulation(df, MAX_JUMP_LY, start_idx)

    max_arrival = max(node_to_arrival_year.values()) if node_to_arrival_year else 0
    TOTAL_SIM_YEARS = max(max_arrival, TARGET_YEARS)

    fig = plt.figure(figsize=(12, 12))
    ax = fig.add_subplot(111, projection='3d')
    ax.set_facecolor('black')
    fig.patch.set_facecolor('black')
    
    # Pre-calculate star styles
    bg_colors = np.zeros((len(df), 4))
    bg_colors[:, 0:3] = np.array(df['rgb'].tolist())
    bg_colors[:, 3] = UNINFECTED_STAR_ALPHA
    
    background_stars = ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2], 
                                  c=bg_colors, s=df['base_size'] * UNINFECTED_STAR_SIZE_MULT)
    
    infected_scatter = ax.scatter([], [], [], c='yellow')
    
    dummy_segment = [[ [0,0,0], [0,0,0] ]]
    line_collection = Line3DCollection(dummy_segment, colors='#FF3333', alpha=0.6, linewidths=2.0)
    active_lines = Line3DCollection(dummy_segment, colors='#FF3333', alpha=0.7, linewidths=1.5)
    
    ax.add_collection3d(line_collection)
    ax.add_collection3d(active_lines)
    
    line_collection.set_segments([])
    active_lines.set_segments([])
    
    ax.axis('off')
    title = ax.set_title("Astrophage Spread Simulation", color='white', fontsize=18, pad=-20)

    total_frames = DURATION_SECONDS * FPS
    years_per_frame = TOTAL_SIM_YEARS / total_frames

    sol_arrival_year = node_to_arrival_year.get(sol_pos, float('inf'))
    sol_highlight = ax.scatter([sol_coords[0]], [sol_coords[1]], [sol_coords[2]], 
                               c='cyan', s=150, edgecolors='white', marker='*', label='Sol (Target)', zorder=5)
    ax.legend(facecolor='black', labelcolor='white', loc='upper right')

    def update(frame):
        year_float = frame * years_per_frame
        
        # Camera Orientation
        azim = frame * (360 / total_frames)
        elev = 20. + 5 * np.sin(frame * 0.01)
        ax.view_init(elev=elev, azim=azim)
        
        # Update Zoom Level
        zoom_progress = frame / total_frames
        current_zoom = START_ZOOM_FACTOR + (END_ZOOM_FACTOR - START_ZOOM_FACTOR) * zoom_progress
        limit = LOCAL_RADIUS_PC * current_zoom
        ax.set_xlim([-limit, limit])
        ax.set_ylim([-limit, limit])
        ax.set_zlim([-limit, limit])

        # Highlight Sol if reached
        sol_status = "\n"
        if year_float >= sol_arrival_year:
            sol_status = f"\nSol reached year {int(sol_arrival_year)+1}!"
            sol_highlight.set_color('yellow')
            sol_highlight.set_sizes([300])
        else:
            sol_highlight.set_color('cyan')
            sol_highlight.set_sizes([150])
        
        reached_indices = [node for node, arrival in node_to_arrival_year.items() if arrival <= year_float]
        
        if reached_indices:
            cur_coords = coords[reached_indices]
            infected_scatter._offsets3d = (cur_coords[:, 0], cur_coords[:, 1], cur_coords[:, 2])
            
            # Use .values to avoid index alignment issues with Pandas Series in Matplotlib
            infected_scatter.set_sizes(df.iloc[reached_indices]['base_size'].values * INFECTED_STAR_SIZE_MULT)
            
            inf_colors = np.zeros((len(reached_indices), 4))
            star_rgbs = np.array(df.iloc[reached_indices]['rgb'].tolist())
            inf_colors[:, 0:3] = (star_rgbs + [1.0, 1.0, 0.0]) / 2.0
            inf_colors[:, 3] = INFECTED_STAR_ALPHA
            infected_scatter.set_facecolor(inf_colors)
            infected_scatter.set_edgecolor(inf_colors)
        
        current_active_segments = []
        current_completed_edges = []
        
        for child, p in parent_map.items():
            arrival = node_to_arrival_year[child]
            departure = node_to_arrival_year[p]
            if year_float >= arrival:
                current_completed_edges.append([coords[p], coords[child]])
            elif departure <= year_float < arrival:
                t = (year_float - departure) / (arrival - departure)
                current_pos = coords[p] + t * (coords[child] - coords[p])
                current_active_segments.append([coords[p], current_pos])
        
        line_collection.set_segments(current_completed_edges)
        active_lines.set_segments(current_active_segments)
        
        title.set_text(f"Astrophage Spread from {start_star_name}\nTime: {year_float:.1f} Years ({len(reached_indices)} stars){sol_status}")
        return [infected_scatter, line_collection, active_lines, title, background_stars, sol_highlight]

    if is_test:
        print("Running in TEST mode: generating 3 still images...")
        update(0)
        fig.savefig(f"{BASE_NAME}_start.png", dpi=150)
        if sol_arrival_year < TOTAL_SIM_YEARS:
            sol_frame = int(sol_arrival_year / years_per_frame)
            update(sol_frame)
            fig.savefig(f"{BASE_NAME}_sol_reached.png", dpi=150)
        update(total_frames - 1)
        fig.savefig(f"{BASE_NAME}_end.png", dpi=150)
        print("Test stills generated. Done!")
        return

    print(f"Preparing animation ({total_frames} frames, {FPS} FPS)...")
    ani = FuncAnimation(fig, update, frames=total_frames, interval=1000/FPS, blit=False)
    
    print(f"Saving animation to {OUTPUT_FILE}...")
    pbar = tqdm(total=total_frames)
    ani.save(OUTPUT_FILE, writer='ffmpeg', fps=FPS, dpi=120, bitrate=2500, 
             progress_callback=lambda i, n: pbar.update(1))
    pbar.close()
    print("Done!")

if __name__ == "__main__":
    main()
