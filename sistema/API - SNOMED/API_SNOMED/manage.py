#!/usr/bin/env python
"""Utilidad de línea de comandos de Django para la API de terminología SNOMED CT."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    # Protección de tests contra bases remotas (la misma regla que conftest.py para pytest).
    # Se carga .env antes de mirar DATABASE_URL: si no, una URL que solo está en .env no se ve.
    if "test" in sys.argv:
        from pathlib import Path

        from dotenv import load_dotenv

        from config.proteccion_tests import MENSAJE, es_base_remota

        load_dotenv(Path(__file__).resolve().parent / ".env")
        if es_base_remota(os.environ.get("DATABASE_URL", "")):
            sys.stderr.write(f"ERROR: {MENSAJE}\n")
            sys.exit(1)
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
