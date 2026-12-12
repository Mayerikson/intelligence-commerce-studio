"""Núcleo modular de automação de afiliados do Intelligence Commerce Studio."""

from .content import TemplateContentGenerator
from .models import (
    AutomationRun,
    ContentDraft,
    PublicationApproval,
    SearchRequest,
    SignalAssessment,
    SignalEvidence,
    TrendCandidate,
)
from .pipeline import AffiliateAutomation, DraftCreatedAuditFailure
from .signals import SignalRule, WeightedSignalProcessor

__all__ = [
    "AffiliateAutomation",
    "AutomationRun",
    "ContentDraft",
    "DraftCreatedAuditFailure",
    "PublicationApproval",
    "SearchRequest",
    "SignalAssessment",
    "SignalEvidence",
    "SignalRule",
    "TemplateContentGenerator",
    "TrendCandidate",
    "WeightedSignalProcessor",
]
