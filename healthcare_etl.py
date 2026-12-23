import csv
import json
import math
from pathlib import Path


# ===================== HELPERS  =====================

def clean_name(raw: str) -> str:
    return " ".join(raw.split()).title()

def clean_code(raw: str) -> str:
    return raw.strip().upper() 

def parse_positive_cost(raw: str):
    try:
        value = float(raw)
    except (ValueError, TypeError):
        return None
    if value <= 0:
        return None
    return value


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
    approved = []
    rejected = []
    seen = set()  

    for row in raw_rows:
        claim_id = row["claim_id"].strip()
        clinic = row["clinic"]
        patient_id = clean_code(row["patient_id"])
        test_code = clean_code(row["test_code"])
        date = row["date"].strip()

        if patient_id not in active_tiers:
            rejected.append((claim_id, clinic, "uninsured or inactive policy"))
            continue  # skip to the next row

        cost = parse_positive_cost(row["cost"])
        if cost is None:
            rejected.append((claim_id, clinic, "invalid or non-positive cost"))
            continue

        if cost > max_limit:
            rejected.append((claim_id, clinic, f"exceeds max limit ({max_limit})"))
            continue

        key = (patient_id, test_code, date)
        if key in seen:
            rejected.append((claim_id, clinic, "duplicate claim for same test and date"))
            continue
        seen.add(key)

        rate = coverage_rates[active_tiers[patient_id]]
        insurer_pays = round(cost * rate, 2)
        patient_pays = round(cost - insurer_pays, 2)

        approved.append({
            "claim_id": claim_id,
            "clinic": clinic,
            "patient_id": patient_id,
            "patient_name": clean_name(row["patient_name"]),
            "test_code": test_code,
            "date": date,
            "cost": cost,
            "insurer_pays": insurer_pays,
            "patient_pays": patient_pays,
        })

    return approved, rejected

# ===================== LOAD =====================

def load_outputs(approved, rejected, out_dir):
    pass


# ===================== PIPELINE =====================

def run_pipeline(base_dir):
    pass


if __name__ == "__main__":
    pass