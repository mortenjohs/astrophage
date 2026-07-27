import pandas as pd
import numpy as np
import networkx as nx
from scipy.spatial import cKDTree

PC_TO_LY = 3.26156
ASTROPHAGE_SPEED_C = 0.92

def ci_to_rgb(ci):
    """Simple mapping of Color Index (B-V) to RGB colors."""
    if pd.isna(ci):
        return [1.0, 1.0, 1.0] # White default
    
    if ci < -0.3: return [0.7, 0.7, 1.0] # Blue
    if ci < 0.0:  return [0.85, 0.85, 1.0] # Blue-white
    if ci < 0.4:  return [1.0, 1.0, 1.0] # White
    if ci < 0.8:  return [1.0, 1.0, 0.8] # Yellow-white (Sol)
    if ci < 1.2:  return [1.0, 0.8, 0.6] # Orange
    return [1.0, 0.6, 0.6] # Red

def load_and_filter_data(csv_path, radius_pc):
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=['x', 'y', 'z'])
    dist_from_sol = np.sqrt(df['x']**2 + df['y']**2 + df['z']**2)
    df = df[dist_from_sol <= radius_pc].copy()
    
    # Calculate realistic sizes based on absolute magnitude (absmag)
    df['base_size'] = np.clip((15 - df['absmag']) * 0.5, 0.5, 20)
    # Calculate star colors
    rgbs = [ci_to_rgb(ci) for ci in df['ci']]
    df['rgb'] = rgbs
    df['rgb_str'] = [f"rgb({int(r*255)},{int(g*255)},{int(b*255)})" for r, g, b in rgbs]
    df['inf_rgb_str'] = [f"rgb({int((r+1.0)/2*255)},{int((g+1.0)/2*255)},{int(b/2*255)})" for r, g, b in rgbs]
    
    return df

def run_simulation(df, max_jump_ly, start_idx):
    coords = df[['x', 'y', 'z']].values
    max_jump_pc = max_jump_ly / PC_TO_LY
    
    tree = cKDTree(coords)
    pairs = list(tree.query_pairs(max_jump_pc))
    
    G = nx.Graph()
    G.add_nodes_from(range(len(df)))
    for u, v in pairs:
        d_ly = np.linalg.norm(coords[u] - coords[v]) * PC_TO_LY
        travel_time_years = d_ly / ASTROPHAGE_SPEED_C
        G.add_edge(u, v, weight=travel_time_years)
    
    # Dijkstra to calculate infection times
    distances_from_start, predecessors_dict = nx.single_source_dijkstra(G, start_idx, weight='weight')
    
    node_to_arrival_year = distances_from_start
    parent_map = {child: path[-2] for child, path in predecessors_dict.items() if len(path) > 1}
    
    return node_to_arrival_year, parent_map
