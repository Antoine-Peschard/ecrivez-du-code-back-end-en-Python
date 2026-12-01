from datetime import date

import pytest

from leave.models import Employee
from leave.policies import FixedTermContractPolicy
from leave.policies import ContractType
from leave.composition import build_leave_service
from leave.composition import build_policy_resolver
from leave.services import LeaveService


def test_fixed_term_policy_counts_only_full_months():
    policy = FixedTermContractPolicy()
    employee = Employee(hire_date=date(2026, 3, 15))

    entitlement = policy.compute_entitlement(employee, date(2026, 10, 20))

    assert entitlement == pytest.approx(14.56)

def test_composition_builds_leave_service():
    assert isinstance(build_leave_service(), LeaveService)


def test_fixed_term_policy_uses_setting(settings):
    settings.HAMAC_FIXED_TERM_DAYS_PER_FULL_MONTH = 3.0

    policy = build_policy_resolver().policy_for(ContractType.FIXED_TERM)

    assert policy.days_per_full_month == 3.0    