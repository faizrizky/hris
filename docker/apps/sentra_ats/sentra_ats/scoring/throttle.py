# Copyright (c) 2026, HRIS Team and contributors
# For license information, please see license.txt

"""One CV at a time, and only while the server has room. Reading a PDF and scoring it is CPU heavy; a bulk upload of
hundreds must not starve the people using the site."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from contextlib import contextmanager

from sentra_ats.scoring import intake


def wait_for_turn(
	load: Callable[[], tuple[float, float, float]] = os.getloadavg,
	cpus: Callable[[], int | None] = os.cpu_count,
	sleep: Callable[[float], None] = time.sleep,
) -> int:
	"""Pause while the 1-minute load per CPU is above the limit. Returns how many pauses it took (0 = server had room)."""
	for waited in range(intake.LOAD_MAX_WAITS):
		if not intake.server_busy(load()[0], cpus() or 1):
			return waited
		sleep(intake.LOAD_PAUSE_SECONDS)
	return intake.LOAD_MAX_WAITS


@contextmanager
def one_cv_at_a_time(timeout: int = 900):
	"""A site-wide lock, so two workers never parse CVs at the same time (the lock waits, it does not skip)."""
	from frappe.utils.synchronization import filelock

	with filelock("sentra_cv_processing", timeout=timeout):
		yield
