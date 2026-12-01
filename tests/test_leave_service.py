import pytest

from leave.composition import build_policy_resolver
from leave.models import Employee
from leave.services import ApprovalResult, LeaveService


class FakeNotifier:
    def __init__(self) -> None:
        self.sent: list[tuple[Employee, str]] = []

    def notify(self, employee: Employee, message: str) -> None:
        self.sent.append((employee, message))


@pytest.mark.django_db
def test_approval_notifies_the_employee(demo_data):
    notifier = FakeNotifier()
    service = LeaveService(build_policy_resolver(), notifier)

    result = service.approve(1)

    assert result == ApprovalResult.APPROVED
    assert len(notifier.sent) == 1
    employee, message = notifier.sent[0]
    assert employee.pk == 1
    assert "approuvée" in message