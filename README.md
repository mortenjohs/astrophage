# Astrophage Universe Visualization

A 3D simulation of the "Astrophage" spread across the local stellar neighborhood, inspired by Andy Weir's *Project Hail Mary*.

## Overview

This project visualizes the exponential spread of Astrophage starting from **Tau Ceti** and moving toward **Sol**. The simulation uses real-world stellar data from the **HYG Database (v4.2)** to map out stars and simulate interstellar "jumps" based on biological constraints.

### Core Mechanics
- **Star Map:** Real 3D coordinates (X, Y, Z) in parsecs, centered on Sol.
- **Jump Limit:** 8 lightyears (~2.45 parsecs). Astrophage can only survive a journey between stars within this distance.
- **Time Scaling:** Each jump represents an 8-year generational step.
- **Dynamic Visualization:** A 5-minute animated fly-through starting with a tight zoom on Sol and gradually expanding to show the breadth of the infection.

## Visual Features
- **Red Lines:** Show the paths (edges) the Astrophage took to infect new star systems.
- **Traveling Lines:** Smoothly animated segments showing the Astrophage currently in transit between stars.
- **Star Indicators:** 
  - **White:** Uninfected stars.
  - **Yellow:** Infected stars.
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

2. **Run the Simulation:**
   ```bash
   source venv/bin/activate
   python simulate.py
   ```
   *Note: Generating a 5-minute video (9,000 frames) at 30 FPS can take significant time depending on your CPU/GPU.*

## Project Structure
- `simulate.py`: The main simulation and rendering engine.
- `setup.sh`: Environment and data preparation script.
- `requirements.txt`: Python dependencies (`pandas`, `numpy`, `networkx`, `matplotlib`, `scipy`, `tqdm`).
- `hygdata.csv`: The stellar database (downloaded during setup).

## Scientific Data Source
The stellar coordinates are provided by the [HYG Database](https://astronexus.com/projects/hyg), which combines the Hipparcos, Yale Bright Star, and Gliese catalogs.
