#!/usr/bin/env python
"""Utilidad de línea de comandos de Django para la API de terminología SNOMED CT."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    # Protección de tests contra bases remotas
    if "test" in sys.argv:
        db_url = os.environ.get("DATABASE_URL", "")
        if "supabase" in db_url.lower() or "pooler" in db_url.lower():
            sys.stderr.write("ERROR: Los tests solo se pueden ejecutar contra una base de datos local. DATABASE_URL contiene 'supabase' o 'pooler'.\n")
            sys.exit(1)
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
