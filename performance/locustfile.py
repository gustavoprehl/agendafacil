"""Load test for AgendaFácil (Desafio 3).

Scenario selected by ``AGENDAFACIL_PERF_SCENARIO``:

* ``availability`` (default) – ``GET /appointments/availability`` for random future dates.
* ``create`` – ``POST /appointments`` with a distinct, non-overlapping slot per request, so
  measured errors are infrastructure errors and not RN04 conflicts.

Run headless through ``performance/run_experiment_a.sh`` / ``run_experiment_b.sh``.
"""

import itertools
import os
import random
from datetime import date, datetime, time, timedelta

from locust import HttpUser, between, task

SCENARIO = os.getenv("AGENDAFACIL_PERF_SCENARIO", "availability")
SLOTS_PER_DAY = 20  # 08:00-18:00 with 30 min slots
SLOT_MINUTES = 30
_slot_counter = itertools.count()


def next_free_slot(today: date | None = None) -> datetime:
    """Distinct 30-minute slots, starting tomorrow 08:00, filling each day before the next."""
    n = next(_slot_counter)
    day = (today or date.today()) + timedelta(days=1 + n // SLOTS_PER_DAY)
    offset = timedelta(minutes=SLOT_MINUTES * (n % SLOTS_PER_DAY))
    return datetime.combine(day, time(8, 0)) + offset


class AgendaFacilUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self) -> None:
        response = self.client.get("/services", name="/services (setup)")
        services = response.json() if response.ok else []
        self.service_ids = [s["id"] for s in services] or [1]
        # Shortest service, so create-scenario slots never overlap each other.
        self.short_service_id = min(
            services, key=lambda s: s["duration_minutes"], default={"id": 1}
        )["id"]

    @task
    def run_scenario(self) -> None:
        if SCENARIO == "create":
            self.create_appointment()
        else:
            self.check_availability()

    def check_availability(self) -> None:
        day = date.today() + timedelta(days=random.randint(1, 14))
        self.client.get(
            "/appointments/availability",
            params={"service_id": random.choice(self.service_ids), "date": day.isoformat()},
            name="/appointments/availability",
        )

    def create_appointment(self) -> None:
        self.client.post(
            "/appointments",
            json={
                "customer_name": "Cliente Carga",
                "customer_contact": "carga@example.com",
                "service_id": self.short_service_id,
                "start_at": next_free_slot().isoformat(),
            },
            name="/appointments [POST]",
        )
