# Astrophage Universe Visualization

A 3D simulation of the "Astrophage" spread across the local stellar neighborhood, inspired by Andy Weir's *Project Hail Mary*.

## Overview

This project visualizes the exponential spread of Astrophage starting from **Tau Ceti** and moving toward **Sol**. The simulation uses real-world stellar data from the **HYG Database (v4.2)** to map out stars and simulate interstellar "jumps" based on biological constraints.

### Core Mechanics
- **Star Map:** Real 3D coordinates (X, Y, Z) in parsecs, centered on Sol.
- **Jump Limit:** 8 lightyears (~2.45 parsecs). Astrophage can only survive a journey between stars within this distance.
- **Time Scaling:** Spread moves at the speed of light (1 ly = 1 year).
- **Dynamic Visualization:** An animated fly-through starting with a tight zoom on Sol and gradually expanding to show the breadth of the infection.

## Visual Features
- **Red Lines:** Show the paths (edges) the Astrophage took to infect new star systems.
- **Yellow/Orange Traveling Lines:** Smoothly animated segments showing the Astrophage currently in transit between stars.
- **Star Indicators:** 
  - **Star Color/Size:** Realistic stellar colors (based on Color Index) and sizes (based on Absolute Magnitude).
  - **Yellow Tint:** Indicates an infected star system.
  - **Cyan Star (⭐):** Sol (Target). Turns yellow and pulses when reached.

## Prerequisites

- **Python 3.10+**
- **FFmpeg:** Required by Matplotlib to save the `.mp4` video.

## Setup & Usage

1. **Initialize Environment & Data:**
   The `setup.sh` script will create a virtual environment, install dependencies, and download the ~13MB HYG database.
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

2. **Generate Simulation Video:**
   The `simulate.py` script creates a high-quality 3D animation using Matplotlib and FFmpeg.
   
   - **Production Mode (Full Movie):**
     Generates a 5-minute video (9,000 frames). This takes significant time.
     ```bash
     source venv/bin/activate
     python simulate.py
     ```
   
   - **Test Mode (3 Stills):**
     Generates only the first frame, the Sol-reached frame, and the final frame as `.png` images. Great for verifying look and feel.
     ```bash
     source venv/bin/activate
     python simulate.py test
     ```

3. **Interactive Visualization:**
   Launch the Streamlit dashboard to explore the simulation interactively.
   ```bash
   source venv/bin/activate
   streamlit run interactive.py
   ```
   - **Start Star:** Choose any star within the neighborhood as the source.
   - **Max Jump:** Adjust the interstellar travel constraint in real-time.
   - **Timeline Slider:** Scrub through years to see the spread front move.
   - **Play Button:** Animate the spread live with adjustable speed.

## Project Structure
- `core.py`: Shared simulation logic (Dijkstra, data filtering, realistic star mapping).
- `simulate.py`: High-quality video generation engine (Matplotlib/FFmpeg).
- `interactive.py`: Web-based interactive tool (Streamlit/Plotly).
- `setup.sh`: Environment and data preparation script.
- `requirements.txt`: Python dependencies.
- `hygdata.csv`: The stellar database (downloaded during setup).

## Scientific Data Source
The stellar coordinates and properties are provided by the [HYG Database](https://astronexus.com/projects/hyg), which combines the Hipparcos, Yale Bright Star, and Gliese catalogs.
