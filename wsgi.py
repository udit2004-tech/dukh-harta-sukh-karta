"""PythonAnywhere WSGI entry point.

In the PythonAnywhere Web tab, edit the WSGI configuration file so it
imports `application` from this project. Replace YOUR_USERNAME below
with your PythonAnywhere username (suggested: dukhharta), and set the
project folder name if you uploaded it with a different name.
"""
import os
import sys

# --- EDIT THESE TWO LINES FOR PYTHONANYWHERE ---
USERNAME = "YOUR_USERNAME"          # e.g. "dukhharta"
PROJECT_FOLDER = "dukh-harta-sukh-karta-python"
# ----------------------------------------------

project_home = f"/home/{USERNAME}/{PROJECT_FOLDER}"
if os.path.isdir(project_home) and project_home not in sys.path:
    sys.path.insert(0, project_home)
elif os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault("APP_ENV", "production")

from app import app as application  # noqa: E402,F401
