import pytest

from leave.composition import build_policy_resolver
from leave.models import Employee
from leave.services import ApprovalResult, LeaveService, LeaveRequest, LeaveStatus, RefusalResult
from leave.services import count_working_days

from datetime import date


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


@pytest.mark.django_db
def test_approving_twice_only_counts_day_once(demo_data):
    notifier = FakeNotifier()
    service = LeaveService(build_policy_resolver(), notifier)
    days_before = Employee.objects.get(pk=1).days_taken


    first = service.approve(1)
    second = service.approve(1)


    assert first == ApprovalResult.APPROVED
    assert second == ApprovalResult.ALREADY_PROCESSED
    assert Employee.objects.get(pk=1).days_taken == days_before +5
    assert len(notifier.sent) == 1


@pytest.mark.django_db
def test_refused_request_cannot_be_approved(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())


    result = service.approve(5)


    assert result == ApprovalResult.ALREADY_PROCESSED
    assert LeaveRequest.objects.get(pk=5).status == LeaveStatus.REFUSED   


@pytest.mark.django_db
def test_get_requests_returns_all_requests(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())

    requests = service.get_requests()

    assert len(requests) == 8


@pytest.mark.django_db
def test_get_request_returns_none_when_unknown(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())

    assert service.get_request(999) is None


@pytest.mark.django_db
def test_refusing_does_not_consume_days(demo_data):
    notifier = FakeNotifier()
    service = LeaveService(build_policy_resolver(), notifier)
    days_before = Employee.objects.get(pk=1).days_taken


    result = service.refuse(1)


    assert result == RefusalResult.REFUSED
    assert LeaveRequest.objects.get(pk=1).status == LeaveStatus.REFUSED
    assert Employee.objects.get(pk=1).days_taken == days_before
    assert len(notifier.sent) == 1


@pytest.mark.django_db
def test_cannot_refuse_an_approved_request(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())


    result = service.refuse(2)


    assert result == RefusalResult.ALREADY_PROCESSED
    assert LeaveRequest.objects.get(pk=2).status == LeaveStatus.APPROVED


@pytest.mark.django_db
def test_refusing_unknown_request(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())


    assert service.refuse(999) == RefusalResult.NOT_FOUND


def test_full_week_monday_to_friday():
    assert count_working_days(date(2026, 11, 9), date(2026, 11, 13)) == 5


def test_period_spanning_a_weekend():
    assert count_working_days(date(2026, 11, 13), date(2026, 11, 17)) == 3


def test_weekend_only():
    assert count_working_days(date(2026, 11, 14), date(2026, 11, 15)) == 0


def test_single_weekday():
    assert count_working_days(date(2026, 11, 9), date(2026, 11, 9)) == 1



@pytest.mark.django_db
def test_create_compute_working_days(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())

    leave_request = service.create(1, date(2026, 11, 9), date(2026, 11, 13))

    assert leave_request is not None
    assert leave_request.working_days == 5
    assert leave_request.status == LeaveStatus.PENDING
    assert LeaveRequest.objects.count() == 9


@pytest.mark.django_db
def test_create_skips_weekend(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())

    leave_request = service.create(1, date(2026, 11, 13), date(2026, 11, 17))

    assert leave_request.working_days == 3


@pytest.mark.django_db
def test_create_for_unknown_employee(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())


    assert service.create(999, date(2026, 11, 9), date(2026, 11, 13)) is None
    assert LeaveRequest.objects.count() == 8


@pytest.mark.django_db
def test_get_requests_filters_by_status(demo_data):
    service = LeaveService(build_policy_resolver(), FakeNotifier())

    pending = service.get_requests(status=LeaveStatus.PENDING)

    assert len(pending) == 4
    assert all(r.status == LeaveStatus.PENDING for r in pending)