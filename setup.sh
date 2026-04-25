#!/bin/bash
set -e

echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

echo "Upgrading pip and installing requirements..."
pip install --upgrade pip
pip install -r requirements.txt

echo "Downloading HYG database..."
if [ ! -f hygdata.csv ]; then
    rm -f hygdata_v3.csv hygdata_v3.csv.gz hygdata.csv.gz
    curl -L https://astronexus.com/downloads/catalogs/hygdata_v42.csv.gz -o hygdata.csv.gz
    gunzip hygdata.csv.gz
    mv hygdata_v42.csv hygdata.csv
    echo "HYG database downloaded and extracted."
else
    echo "HYG database already exists."
fi

echo "Setup complete."
