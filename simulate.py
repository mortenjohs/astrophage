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

# Parameters
MAX_JUMP_LY = 8.0
PC_TO_LY = 3.26156
MAX_JUMP_PC = MAX_JUMP_LY / PC_TO_LY
YEARS_PER_JUMP = 8.0 # Each jump represents 8 years
LOCAL_RADIUS_PC = 50.0 
START_ZOOM_FACTOR = 0.04
END_ZOOM_FACTOR = 0.80
UNINFECTED_STAR_SIZE_MULT = 2.0
INFECTED_STAR_SIZE_MULT = 3.0
UNINFECTED_STAR_ALPHA = 0.6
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

def ci_to_rgb(ci):
    """Simple mapping of Color Index (B-V) to RGB colors."""
    if pd.isna(ci):
        return [1.0, 1.0, 1.0] # White default
    
    # Very rough approximation of stellar colors
    if ci < -0.3: return [0.7, 0.7, 1.0] # Blue
    if ci < 0.0:  return [0.85, 0.85, 1.0] # Blue-white
    if ci < 0.4:  return [1.0, 1.0, 1.0] # White
    if ci < 0.8:  return [1.0, 1.0, 0.8] # Yellow-white (Sol)
    if ci < 1.2:  return [1.0, 0.8, 0.6] # Orange
    return [1.0, 0.6, 0.6] # Red

def main():
    log_parameters()
    is_test = len(sys.argv) > 1 and sys.argv[1] == "test"
    
    print(f"Loading data from {CSV_PATH}...")
    df = pd.read_csv(CSV_PATH)
    
    df = df.dropna(subset=['x', 'y', 'z'])
    dist_from_sol = np.sqrt(df['x']**2 + df['y']**2 + df['z']**2)
    df = df[dist_from_sol <= LOCAL_RADIUS_PC].copy()
    
    print(f"Number of stars in local neighborhood ({LOCAL_RADIUS_PC} pc): {len(df)}")
    
    coords = df[['x', 'y', 'z']].values
    star_ids = df['id'].values
    
    # Calculate realistic sizes based on absolute magnitude (absmag)
    # Lower absmag = brighter star.
    # Map range (~ -10 to 15) to a size range.
    base_sizes = np.clip((15 - df['absmag']) * 0.5, 0.5, 20)
    
    # Calculate star colors based on Color Index (ci)
    star_rgbs = np.array([ci_to_rgb(ci) for ci in df['ci']])
    
    tree = cKDTree(coords)
    print(f"Finding jumps (max {MAX_JUMP_LY} ly / {MAX_JUMP_PC:.2f} pc)...")
    pairs = tree.query_pairs(MAX_JUMP_PC)
    
    G = nx.Graph()
    G.add_nodes_from(range(len(df)))
    
    # Add weights to edges (distance in lightyears)
    for u, v in pairs:
        d = np.linalg.norm(coords[u] - coords[v]) * PC_TO_LY
        G.add_edge(u, v, weight=d)
    
    components = sorted(nx.connected_components(G), key=len, reverse=True)
    if not components:
        print("No connected components found!")
        return
        
    largest_comp = list(components[0])
    
    # Find Tau Ceti by HD number (10700)
    tau_ceti_matches = df[df['hd'] == 10700]
    if not tau_ceti_matches.empty:
        start_idx = df.index.get_loc(tau_ceti_matches.index[0])
    else:
        print("Tau Ceti not found, defaulting to largest component start.")
        start_idx = largest_comp[0]

    start_star_name = df.iloc[start_idx]['proper']
    if pd.isna(start_star_name) or start_star_name == "":
        if df.iloc[start_idx]['hd'] == 10700:
            start_star_name = "Tau Ceti"
        else:
            start_star_name = f"Star {star_ids[start_idx]}"
    
    print(f"Starting spread from {start_star_name}...")
    
    # Find Sol's position for highlighting
    sol_matches = df[df['proper'] == 'Sol']
    sol_pos = -1
    sol_coords = [0, 0, 0]
    if not sol_matches.empty:
        sol_pos = df.index.get_loc(sol_matches.index[0])
        sol_coords = coords[sol_pos]
    
    # Dijkstra to calculate infection times (at speed of light)
    print("Calculating infection times using Dijkstra (speed of light)...")
    distances_from_start, predecessors_dict = nx.single_source_dijkstra(G, start_idx, weight='weight')
    
    node_to_arrival_year = distances_from_start
    parent_map = {child: path[-2] for child, path in predecessors_dict.items() if len(path) > 1}

    max_arrival = max(node_to_arrival_year.values()) if node_to_arrival_year else 0
    print(f"Total spread time to furthest reachable star: {max_arrival:.1f} years.")
    
    TOTAL_SIM_YEARS = max(max_arrival, TARGET_YEARS)

    fig = plt.figure(figsize=(12, 12))
    ax = fig.add_subplot(111, projection='3d')
    ax.set_facecolor('black')
    fig.patch.set_facecolor('black')
    
    # Initial background stars (static colors/alphas, no depth fading)
    bg_colors = np.zeros((len(coords), 4))
    bg_colors[:, 0:3] = star_rgbs
    bg_colors[:, 3] = UNINFECTED_STAR_ALPHA
    
    background_stars = ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2], 
                                  c=bg_colors, s=base_sizes * UNINFECTED_STAR_SIZE_MULT)
    
    infected_scatter = ax.scatter([], [], [], c='yellow')
    
    dummy_segment = [[ [0,0,0], [0,0,0] ]]
    line_collection = Line3DCollection(dummy_segment, colors='#FF3333', alpha=0.5, linewidths=1.5)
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
        
        # Stars reached by year_float
        reached_indices = [node for node, arrival in node_to_arrival_year.items() if arrival <= year_float]
        
        if reached_indices:
            cur_coords = coords[reached_indices]
            infected_scatter._offsets3d = (cur_coords[:, 0], cur_coords[:, 1], cur_coords[:, 2])
            
            # Use pre-calculated sizes for infected stars too, but larger
            # Use .values to avoid index alignment issues
            infected_scatter.set_sizes(base_sizes.values[reached_indices] * INFECTED_STAR_SIZE_MULT)
            
            # Infected stars maintain their star colors but with high alpha and yellow tint
            inf_colors = np.zeros((len(reached_indices), 4))
            inf_colors[:, 0:3] = star_rgbs[reached_indices]
            inf_colors[:, 0:3] = (inf_colors[:, 0:3] + [1.0, 1.0, 0.0]) / 2.0 # Yellowish blend
            inf_colors[:, 3] = INFECTED_STAR_ALPHA
            infected_scatter.set_facecolor(inf_colors)
            infected_scatter.set_edgecolor(inf_colors)
        
        # Active and completed edges
        current_active_segments = []
        current_completed_edges = []
        
        for child, p in parent_map.items():
            arrival = node_to_arrival_year[child]
            departure = node_to_arrival_year[p]
            
            if year_float >= arrival:
                current_completed_edges.append([coords[p], coords[child]])
            elif departure <= year_float < arrival:
                t = (year_float - departure) / (arrival - departure)
                origin = coords[p]
                target = coords[child]
                current_pos = origin + t * (target - origin)
                current_active_segments.append([origin, current_pos])
        
        line_collection.set_segments(current_completed_edges)
        active_lines.set_segments(current_active_segments)
        
        title.set_text(f"Astrophage Spread from {start_star_name}\nTime: {year_float:.1f} Years ({len(reached_indices)} stars){sol_status}")
        return [infected_scatter, line_collection, active_lines, title, background_stars, sol_highlight]

    print(f"Preparing animation ({total_frames} frames, {FPS} FPS)...")
    
    if is_test:
        print("Running in TEST mode: generating 3 still images...")
        # First frame
        update(0)
        fig.savefig(f"{BASE_NAME}_start.png", dpi=150)
        
        # When sol is reached
        if sol_arrival_year < TOTAL_SIM_YEARS:
            sol_frame = int(sol_arrival_year / years_per_frame)
            update(sol_frame)
            fig.savefig(f"{BASE_NAME}_sol_reached.png", dpi=150)
        
        # Last frame
        update(total_frames - 1)
        fig.savefig(f"{BASE_NAME}_end.png", dpi=150)
        print("Test stills generated. Done!")
        return

    ani = FuncAnimation(fig, update, frames=total_frames, interval=1000/FPS, blit=False)
    
    print(f"Saving animation to {OUTPUT_FILE}...")
    pbar = tqdm(total=total_frames)
    ani.save(OUTPUT_FILE, writer='ffmpeg', fps=FPS, dpi=120, bitrate=2500, 
             progress_callback=lambda i, n: pbar.update(1))
    pbar.close()
    print("Done!")

if __name__ == "__main__":
    main()
