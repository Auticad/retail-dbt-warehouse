"""Controlla che ogni modello dbt abbia una descrizione (criterio: 100 % dei modelli descritti).

Va lanciato dopo `dbt docs generate` o `dbt parse`, dalla radice del progetto:
    python scripts/controlla_descrizioni.py
"""
import json
import sys

with open("target/manifest.json", encoding="utf-8") as f:
    manifest = json.load(f)

modelli = [n for n in manifest["nodes"].values() if n["resource_type"] == "model"]
senza = [n["name"] for n in modelli if not (n.get("description") or "").strip()]
colonne = [(n["name"], c) for n in modelli for c in n["columns"].values()]
colonne_senza = [f"{m}.{c['name']}" for m, c in colonne if not (c.get("description") or "").strip()]

print(f"Modelli: {len(modelli)}, con descrizione: {len(modelli) - len(senza)}")
print(f"Colonne documentate nei file YAML: {len(colonne)}, senza descrizione: {len(colonne_senza)}")
if senza:
    sys.exit(f"Modelli senza descrizione: {', '.join(senza)}")
