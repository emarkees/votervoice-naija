#!/usr/bin/env python3
"""
Executes 03_track3_multilingual_faq_retrieval.ipynb using nbclient
and saves the executed notebook in place with all outputs populated.
"""
import sys
from pathlib import Path
import nbformat
from nbclient import NotebookClient

nb_path = Path("/home/gamp/Music/votervoice-naija/notebooks/03_track3_multilingual_faq_retrieval.ipynb")

print(f"Reading notebook from: {nb_path}")
with open(nb_path, "r", encoding="utf-8") as f:
    nb = nbformat.read(f, as_version=4)

client = NotebookClient(
    nb,
    timeout=600,
    kernel_name="python3",
    resources={"metadata": {"path": str(nb_path.parent)}}
)

print("Executing notebook cells...")
client.execute()

print(f"Saving executed notebook to: {nb_path}")
with open(nb_path, "w", encoding="utf-8") as f:
    nbformat.write(nb, f)

print("✓ Successfully executed and saved notebook with all cell outputs!")
