import csv
import json
import math
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
 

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
            continue  
        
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
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    approved_fields = [
        "claim_id",
        "clinic",
        "patient_id",
        "patient_name",
        "test_code",
        "date",
        "cost",
        "insurer_pays",
        "patient_pays",
    ]
    with (out_dir / "approved_claims.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=approved_fields)
        writer.writeheader()
        writer.writerows(approved)

    with (out_dir / "rejected_claims.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["claim_id", "clinic", "reason"])
        writer.writerows(rejected)

    payout_by_clinic = {}
    for item in approved:
        clinic = item["clinic"]
        payout_by_clinic[clinic] = round(
            payout_by_clinic.get(clinic, 0.0) + item["insurer_pays"], 2
        )

    summary = {
        "total_approved": len(approved),
        "total_rejected": len(rejected),
        "unique_patients_served": len({item["patient_id"] for item in approved}),
        "unique_tests_performed": sorted({item["test_code"] for item in approved}),
        "insurer_payout_by_clinic": dict(sorted(payout_by_clinic.items())),
        "total_insurer_payout": round(sum(payout_by_clinic.values()), 2),
    }

    with (out_dir / "clinic_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary
# ===================== PIPELINE =====================

def run_pipeline(base_dir):
    base_dir = Path(base_dir)
    raw_dir = base_dir / "data" / "raw"
    out_dir = base_dir / "output"
    active_tiers, coverage_rates, max_limit = load_policies(raw_dir / "insurance_policies.json")
    raw_rows = extract_claims(raw_dir)
    approved, rejected = transform_claims(raw_rows, active_tiers, coverage_rates, max_limit)

    return load_outputs(approved, rejected, out_dir)

# ======================== Dashboard ====================
def show_dashboard(summary: dict):
    fig, ax = plt.subplot_mosaic(
        [
            ["total", "approved", "rejected", "patients"],
            ["payout", "payout", "payout", "payout"],
            ["status", "status", "status", "status"],
            ["tests", "tests", "tests", "tests"],
        ],
        figsize=(10, 6),
        height_ratios=[.5, .5, .5, .5],
        layout="constrained",
        facecolor="#EBF3F4"
    )
    fig.suptitle("NileCare Claims Summary", fontsize=18, fontweight="bold")
 
    approved = summary["total_approved"]
    rejected = summary["total_rejected"]
 
    cards = {
        "total": ("Total insurer payout", f"{summary['total_insurer_payout']:,.2f}"),
        "approved": ("Approved claims", approved),
        "rejected": ("Rejected claims", rejected),
        "patients": ("Patients served", summary["unique_patients_served"]),
    }
    for name, (title, value) in cards.items():
        ax[name].set_xticks([])
        ax[name].set_yticks([])
        ax[name].text(0.08, 0.7, title, color="gray")
        ax[name].text(0.08, 0.25, value, fontsize=20, fontweight="bold")
 
    payouts = dict(sorted(summary["insurer_payout_by_clinic"].items(), key=lambda item: item[1]))
    largest = max(payouts.values(), default=0) or 1
    box = ax["payout"]
    for y, (clinic, amount) in enumerate(payouts.items()):
        box.barh(y, amount, height=0.5, color="#2a78d6")
        box.text(-0.15 * largest, y, clinic, va="center")
        box.text(1.17 * largest, y, f"{amount:,.2f}", va="center", ha="right", fontweight="bold")
    box.set_xlim(-0.17 * largest, 1.19 * largest)
    box.set_ylim(-0.6, len(payouts) + 0.4) 
    box.text(0.015, 0.82, "Insurer payout by clinic", transform=box.transAxes, va="center", fontweight="bold")
    box.set_xticks([])
    box.set_yticks([])

    total = (approved + rejected) or 1
    box = ax["status"]
    box.barh(0, approved, height=0.45, color="#0ca30c")
    box.barh(0, rejected, height=0.45, left=approved, color="#d03b3b")
    box.set_xlim(-0.015 * total, 1.015 * total)
    box.set_ylim(-1, 1)
    box.text(0.015, 0.82, "Claim status", transform=box.transAxes, va="center", fontweight="bold")
    box.text(
        0.015, 0.14,
        f"✓ Approved {approved} ({approved / total:.0%})    ✕ Rejected {rejected} ({rejected / total:.0%})",
        transform=box.transAxes, va="center", color="gray",
    )
    box.set_xticks([])
    box.set_yticks([])

    box = ax["tests"]
    box.text(0.015, 0.75, "Tests performed", transform=box.transAxes, va="center", fontweight="bold")
    box.text(0.015, 0.3, "     ".join(summary["unique_tests_performed"]), transform=box.transAxes, va="center")
    box.set_xticks([])
    box.set_yticks([])
    fig.get_layout_engine().set(w_pad=0.1, h_pad=0.1)
    fig.canvas.draw() 
    for box in ax.values():
        size = box.get_window_extent()
        box.patch.set_visible(False)
        for border in box.spines.values():
            border.set_visible(False)
        card = FancyBboxPatch(
            (0, 0), 1, 1,
            boxstyle=f"round,pad=0,rounding_size={10 / size.width}",
            mutation_aspect=size.width / size.height,
            facecolor="#EBF3F4",
            edgecolor="#d5dbd8",
            transform=box.transAxes,
            zorder=-1,
        )
        box.add_patch(card)
        for bar in box.patches:
            if bar is not card:
                bar.set_clip_path(card)
    plt.show()
 
if __name__ == "__main__":
  assert clean_name(" ahmed hassan ") == "Ahmed Hassan"
  assert clean_code(" cbc ") == "CBC"
  assert parse_positive_cost("250.50") == 250.5
  assert parse_positive_cost("-10") is None
  assert parse_positive_cost("abc") is None
  summary = run_pipeline(Path("."))
  show_dashboard(summary)
  assert summary["total_approved"] == 5
  assert summary["total_rejected"] == 6
  assert summary["total_insurer_payout"] == 2315.0
  print("All ETL pipeline tests passed!")