import csv
import json
import math
from pathlib import Path


# ===================== HELPERS  =====================

def clean_name(raw):
    pass


def clean_code(raw):
    pass


def parse_positive_cost(raw):
    pass


# ===================== EXTRACT  =====================

def extract_claims(raw_dir):
    all_rows = []
    files = sorted(Path(raw_dir).glob("clinic_*.csv"))

    for file in files:
        clinic = file.stem                       # clinic_cairo
        clinic = clinic.replace("clinic_", "")  
        clinic = clinic.title()                 

        with open(file, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                row["clinic"] = clinic
                all_rows.append(row)
    return all_rows
  


def load_policies(json_path) :
  try :
    with open(json_path,encoding="utf-8") as f :
      rows = json.load(f)
  except FileNotFoundError :
    raise FileNotFoundError(f"Policies file not found: {json_path}")
  except json.JSONDecodeError as e:
      raise ValueError(f"Policies file is not valid JSON: {e}")
  active_tiers = {}
  for d in rows["policies"] :
    if d["active"] :
      active_tiers[d["patient_id"]] = d["tier"]
  return active_tiers, rows["coverage_rates"],float(rows["max_claim_limit"])
    
    

# ===================== TRANSFORM =====================

def transform_claims(raw_rows, active_tiers, coverage_rates, max_limit):
    pass


# ===================== LOAD =====================

def load_outputs(approved, rejected, out_dir):
    pass


# ===================== PIPELINE =====================

def run_pipeline(base_dir):
    pass


if __name__ == "__main__":
    pass