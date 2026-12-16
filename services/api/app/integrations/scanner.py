"""Malware scanning interface. No real scanner is wired in yet (e.g. ClamAV).

DisabledScanner never claims a file is clean: it leaves the status 'pending'. Outside development,
pending files are not analysed (see Settings.scan_enforced)."""
from typing import Protocol


class MalwareScanner(Protocol):
    def scan(self, data: bytes) -> str:  # returns 'clean' | 'infected' | 'error' | 'pending'
        ...


class DisabledScanner:
    def scan(self, data: bytes) -> str:
        return "pending"


def get_scanner() -> MalwareScanner:
    return DisabledScanner()
