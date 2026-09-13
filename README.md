# Astrophage Universe Visualization

A 3D simulation of the "Astrophage" spread across the local stellar neighborhood, inspired by Andy Weir's *Project Hail Mary*.

![AI Assisted](https://img.shields.io/badge/AI%20Assisted-Claude%20%2F%20Gemini-blueviolet)

## AI Assistance Disclosure
Parts of the codebase, boilerplate, or documentation in this repository were written with the assistance of Large Language Models (LLMs) like Claude and Gemini. All logic and generated code have been reviewed, tested, and validated by the maintainer.

## Overview

This project visualizes the interstellar spread of Astrophage starting from **Tau Ceti** (or any origin star system) and propagating toward **Sol** (or any chosen target system). The simulation uses real-world stellar data from the **HYG Database (v4.2)** to map out stars and simulate propagation paths using a graph-based Dijkstra shortest-path algorithm.

### Core Mechanics & Physics
- **Star Map:** Real 3D coordinates $(X, Y, Z)$ in parsecs, centered on Sol.
- **Jump Limit:** Default $8.0$ lightyears ($\approx 2.45$ parsecs) survival range per jump (adjustable with $0.1$ ly precision).
- **Astrophage Speed:** Astrophage travels at **$0.92 \, c$** ($92\%$ the speed of light). Jump travel duration in years is calculated as:
  $$\text{Travel Time (years)} = \frac{\text{Distance (lightyears)}}{0.92}$$
  *(For example, Tau Ceti $\rightarrow$ Sol across the 31.65 ly 5-hop path takes 34.4 years).*
- **Dynamic Visualization:** 3D WebGL fly-through displaying uninfected stars, expanding infection waves, propagation edges, and dynamic target system tracking.

---

## Interactive Applications

### 1. Standalone Single Page HTML5 App (`index.html`)
A pure client-side WebGL application built with Plotly.js, PapaParse, and a custom spatial-grid binary min-heap Dijkstra engine in JavaScript ($< 10\text{ ms}$ computation time).

- **Zero Install / Zero Build:** Runs in any browser. Serve via Python or access online.
  ```bash
  python -m http.server 8000
  # Open http://localhost:8000/index.html
  ```
- **In-Memory Gzip Decompression:** Directly downloads and unzips compressed catalog archives (`.csv.gz`) in browser memory using native `DecompressionStream` or Pako.
- **Dropbox & Cloud Integration:** Automatically transforms Dropbox share links (`www.dropbox.com/...`) into raw stream URLs (`dl.dropboxusercontent.com/...&raw=1`).
- **Source & Target Selectors:** Live searchable autocomplete inputs to select any origin star and any target star.
- **60 FPS WebGL Playback:** Smooth GPU-accelerated client animation loop with zero server latency.

### 2. Streamlit Dashboard (`interactive.py`)
An interactive Python dashboard featuring real-time parameter tweaking.

- **Launch:**
  ```bash
  streamlit run interactive.py
  ```
- **Features:**
  - **Client-Side GPU Engine:** 60 FPS zero-flicker WebGL playback via Plotly frames.
  - **Source & Target Selectors:** Choose any origin and target star system.
  - **Fine Jump Control:** Slider precision of $0.1$ ly increments.

### 3. Video Generator (`simulate.py`)
High-quality Matplotlib/FFmpeg movie generator with camera zoom and timestamped parameter logging.
```bash
python simulate.py        # Full production video
python simulate.py test   # 3 PNG stills check
```

---

## Visual Features
- **Red Lines:** Completed infection path links between star systems.
- **Yellow Active Lines:** Animated wave fronts representing Astrophage currently in transit.
- **Realistic Star Styling:** Colors calculated from astronomical Color Index (B-V) and sizes scaled by Absolute Magnitude.
- **Target Star Marker:** Cyan diamond lozenge marker that turns bright yellow when reached.

---

## Project Structure
- `index.html`: Standalone single-page WebGL app (Plotly.js, PapaParse, spatial min-heap Dijkstra).
- `interactive.py`: Streamlit interactive dashboard with GPU playback mode.
- `core.py`: Python simulation core ($0.92 \, c$ Dijkstra graph search & pandas data loader).
- `simulate.py`: MP4 animation exporter (Matplotlib 3D & FFmpeg).
- `hygdata.csv`: Local stellar database (downloaded during setup or loaded via Dropbox URL).

---

## Scientific Data Source
Stellar coordinates and physical parameters are provided by the [HYG Database](https://astronexus.com/projects/hyg) (v4.2), combining the Hipparcos, Yale Bright Star, and Gliese catalogs.
