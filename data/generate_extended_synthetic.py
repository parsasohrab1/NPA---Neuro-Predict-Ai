"""Generate reproducible synthetic patient records for software testing."""

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path


FIELDS = (
    "patient_id", "first_name", "last_name", "date_of_birth", "gender",
    "education_years", "email", "phone", "visit_date", "mmse_score",
    "moca_score", "memory_score", "attention_score", "executive_function_score",
    "amyloid_beta", "tau_protein", "dopamine_level", "apoe_e4_status",
    "hippocampal_volume", "cortical_thickness", "ventricular_volume",
    "white_matter_hyperintensities", "brain_volume_total", "diagnosis",
    "label", "data_source",
)

# Means and standard deviations for illustrative distributions.
PROFILES = {
    "Normal": {
        "age": (62, 12), "mmse": (28, 1.6), "moca": (26, 2.2),
        "memory": (80, 12), "attention": (79, 12), "executive": (80, 12),
        "amyloid": (650, 110), "tau": (190, 55), "dopamine": (105, 20),
        "hippocampus": (3900, 400), "thickness": (2.5, 0.18),
        "ventricles": (27000, 6000), "apoe_probability": 0.2,
    },
    "Alzheimer": {
        "age": (73, 9), "mmse": (21, 4), "moca": (19, 4),
        "memory": (48, 15), "attention": (53, 14), "executive": (48, 15),
        "amyloid": (430, 130), "tau": (420, 120), "dopamine": (95, 22),
        "hippocampus": (2800, 450), "thickness": (2.1, 0.25),
        "ventricles": (41000, 8000), "apoe_probability": 0.6,
    },
    "Parkinson": {
        "age": (69, 10), "mmse": (26, 2.5), "moca": (23, 3),
        "memory": (69, 13), "attention": (64, 13), "executive": (60, 14),
        "amyloid": (590, 120), "tau": (250, 70), "dopamine": (53, 18),
        "hippocampus": (3500, 430), "thickness": (2.3, 0.22),
        "ventricles": (32000, 6500), "apoe_probability": 0.3,
    },
}


def generate_rows(count: int, seed: int):
    rng = random.Random(seed)
    reference_date = date(2025, 1, 1)
    diagnoses = [
        "Normal" if index % 5 < 3 else "Alzheimer" if index % 5 == 3 else "Parkinson"
        for index in range(count)
    ]
    rng.shuffle(diagnoses)
    for index, diagnosis in enumerate(diagnoses, 1):
        profile = PROFILES[diagnosis]

        def sample(key, low, high, digits=1):
            mean, deviation = profile[key]
            return round(max(low, min(high, rng.gauss(mean, deviation))), digits)

        age = int(sample("age", 40, 95, 0))
        visit = reference_date - timedelta(days=rng.randrange(730))
        birth = visit - timedelta(days=round(age * 365.25))
        patient_id = f"SYN_EXT_{seed}_{index:06d}"
        yield {
            "patient_id": patient_id,
            "first_name": "Synthetic",
            "last_name": f"Patient{index:06d}",
            "date_of_birth": birth.isoformat(),
            "gender": rng.choice(("female", "male")),
            "education_years": rng.randint(5, 25),
            "email": f"{patient_id.lower()}@example.invalid",
            "phone": "",
            "visit_date": visit.isoformat() + "T10:00:00",
            "mmse_score": sample("mmse", 0, 30),
            "moca_score": sample("moca", 0, 30),
            "memory_score": sample("memory", 0, 100),
            "attention_score": sample("attention", 0, 100),
            "executive_function_score": sample("executive", 0, 100),
            "amyloid_beta": sample("amyloid", 100, 1000),
            "tau_protein": sample("tau", 50, 800),
            "dopamine_level": sample("dopamine", 10, 150),
            "apoe_e4_status": int(rng.random() < profile["apoe_probability"]),
            "hippocampal_volume": sample("hippocampus", 1500, 5000),
            "cortical_thickness": sample("thickness", 1.5, 3.0, 2),
            "ventricular_volume": sample("ventricles", 10000, 70000),
            "white_matter_hyperintensities": round(rng.gammavariate(2, 2), 1),
            "brain_volume_total": round(max(700000, min(1600000, rng.gauss(1100000, 90000))), 1),
            "diagnosis": diagnosis,
            "label": ("Normal", "Alzheimer", "Parkinson").index(diagnosis),
            "data_source": "Synthetic",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("data/synthetic/synthetic_patients_5000.csv"))
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(generate_rows(args.count, args.seed))


if __name__ == "__main__":
    main()
