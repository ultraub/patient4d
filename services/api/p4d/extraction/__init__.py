"""Radiology report extraction (pipeline step 1): report text -> structured findings.

Extraction never assigns standard codes. It names each finding (`term`),
links it to a known local concept when there is one, and quotes the report
text it came from. Codes come later, from the concept map or from candidates
a person has reviewed (p4d.mapping_candidates).
"""

from p4d.extraction.base import ReportExtractor, build_extraction, locate_quote
from p4d.extraction.evaluate import score_extractions
from p4d.extraction.fhir import fetch_reports, findings_to_fhir, reports_from_fhir, transaction
from p4d.extraction.gold import GoldReportExtractor, reports_from_case

__all__ = [
    "GoldReportExtractor",
    "ReportExtractor",
    "build_extraction",
    "fetch_reports",
    "findings_to_fhir",
    "locate_quote",
    "reports_from_case",
    "reports_from_fhir",
    "score_extractions",
    "transaction",
]
