"""Measure authenticated patient API latency on 100,000 synthetic rows."""

from datetime import date
from math import ceil
from time import perf_counter

import pytest
from httpx import AsyncClient
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.patient import Gender, Patient


@pytest.mark.performance
@pytest.mark.asyncio
async def test_patient_directory_p95(
    client: AsyncClient, test_db: AsyncSession, auth_headers: dict[str, str]
) -> None:
    patient_count = 100_000
    batch_size = 5_000
    sample_count = 50
    for start in range(1, patient_count + 1, batch_size):
        await test_db.execute(
            insert(Patient),
            [
                {
                    "id": number,
                    "patient_id": f"BENCH-{number:06d}",
                    "first_name": "Synthetic",
                    "last_name": f"Cohort-{number % 1_000:04d}",
                    "date_of_birth": date(1970, 1, 1),
                    "gender": Gender.MALE,
                }
                for number in range(start, start + batch_size)
            ],
        )
    await test_db.commit()

    patients_url = f"{settings.API_V1_PREFIX}/patients/"
    page_size = 25
    cases = (
        ("search", patients_url, {"search": "Cohort-0420", "limit": page_size},
         [420 + 1_000 * index for index in range(page_size)]),
        ("first page", patients_url, {"skip": 0, "limit": page_size},
         list(range(1, page_size + 1))),
        ("last page", patients_url, {"skip": patient_count - page_size, "limit": page_size},
         list(range(patient_count - page_size + 1, patient_count + 1))),
        ("detail", f"{patients_url}{patient_count}", {}, [patient_count]),
    )

    print(f"\nPatient API p95 ({patient_count:,} synthetic rows, SQLite, {sample_count} requests per case)")
    for name, url, params, expected_ids in cases:
        elapsed_ms = []
        for attempt in range(sample_count + 5):
            started = perf_counter()
            response = await client.get(url, params=params, headers=auth_headers)
            duration_ms = (perf_counter() - started) * 1_000

            assert response.status_code == 200, response.text
            records = response.json()
            if isinstance(records, dict):
                records = [records]
            assert [record["id"] for record in records] == expected_ids

            if attempt >= 5:
                elapsed_ms.append(duration_ms)

        p95 = sorted(elapsed_ms)[ceil(len(elapsed_ms) * 0.95) - 1]
        print(f"  {name}: {p95:.2f} ms")
