"""EHR adapter boundary (workstream 5). Everything Patient4D reads from the host EHR goes through here."""

from p4d.ehr.base import EHRAdapter
from p4d.ehr.fixture import FixtureEHRAdapter
from p4d.ehr.wintehr import WintEHRAdapter

__all__ = ["EHRAdapter", "FixtureEHRAdapter", "WintEHRAdapter"]
