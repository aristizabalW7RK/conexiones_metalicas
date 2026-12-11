"""Punto de entrada de la API en Vercel (función serverless de Python).

vercel.json reescribe /api/* hacia esta función; FastAPI recibe la ruta original.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app  # noqa: E402,F401
