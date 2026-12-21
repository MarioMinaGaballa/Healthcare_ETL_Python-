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


# ===================== SPLIT =====================

def calculate_split(cost, rate):
    pass


# ===================== EXTRACT  =====================

def load_policies(json_path):
    pass


def extract_claims(raw_dir):
    pass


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