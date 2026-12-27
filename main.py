#!/usr/bin/env python3
"""Entrypoint: copy PREDICTED.json to /output/PREDICTED.json."""
import os
import shutil

os.makedirs("/output", exist_ok=True)
shutil.copyfile(os.path.join(os.path.dirname(__file__), "PREDICTED.json"),
                "/output/PREDICTED.json")
print("PREDICTED.json copied")
