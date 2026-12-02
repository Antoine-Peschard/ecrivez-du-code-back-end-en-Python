from collections.abc import Callable
from datetime import date
from datetime import date, timedelta
from enum import Enum, auto
from typing import Protocol

from django.db.models import QuerySet

from .models import Employee, LeaveRequest, LeaveStatus
from .policies import ContractType, LeavePolicyResolver

from django.db import transaction


def count_working_days(start: date, end: date) -> int:
        count = 0
        current = start
        while current <= end:
            if current.weekday() <5:
                count += 1
            current += timedelta(days=1)
        return count

class ApprovalResult(Enum):
    APPROVED = auto()
    INSUFFICIENT_BALANCE = auto()
    NOT_FOUND = auto()
    ALREADY_PROCESSED = auto()


class RefusalResult(Enum):
    REFUSED = auto()
    NOT_FOUND = auto()
    ALREADY_PROCESSED = auto()


class LeaveNotifier(Protocol):
    def notify(self, employee: Employee, message: str) -> None: ...


class LeaveService:
    def __init__(
        self,
        policies: LeavePolicyResolver,
        notifier: LeaveNotifier,
        today: Callable[[], date] = date.today,
    ) -> None:
        self._policies = policies
        self._notifier = notifier
        self._today = today

    def get_balance(self, employee_id: int) -> float | None:
        employee = Employee.objects.filter(pk=employee_id).first()
        if employee is None:
            return None
        return self._compute_balance(employee)


    def get_request(self, request_id: int) -> LeaveRequest | None:
        leave_request = LeaveRequest.objects.select_related("employee").filter(pk=request_id).first()
        return leave_request


    def get_requests(self, status: str | None = None) -> QuerySet[LeaveRequest]:
        leave_requests = LeaveRequest.objects.order_by("start_date")
        if status is not None:
            leave_requests = leave_requests.filter(status=status)
        return leave_requests


    @transaction.atomic
    def refuse(self, request_id: int) -> ApprovalResult:
        leave_request =(
            LeaveRequest.objects
            .select_related("employee")
            .filter(pk=request_id)
            .first()
    )
        if leave_request is None:
            return RefusalResult.NOT_FOUND


        if leave_request.status != LeaveStatus.PENDING:
            return RefusalResult.ALREADY_PROCESSED


        leave_request.status = LeaveStatus.REFUSED
        leave_request.save()

        self._notifier.notify(
            leave_request.employee, "Votre demande de congés est refusée."
        )
        return RefusalResult.REFUSED


    @transaction.atomic
    def approve(self, request_id: int) -> ApprovalResult:
        leave_request = (
        LeaveRequest.objects
        .select_related("employee")
        .filter(pk=request_id)
        .first()
    )
        if leave_request is None:
            return ApprovalResult.NOT_FOUND


        if leave_request.status != LeaveStatus.PENDING:
            return ApprovalResult.ALREADY_PROCESSED


        employee = leave_request.employee


        if self._compute_balance(employee) < leave_request.working_days:
            leave_request.status = LeaveStatus.REFUSED
            leave_request.save()
            return ApprovalResult.INSUFFICIENT_BALANCE


        leave_request.status = LeaveStatus.APPROVED
        leave_request.save()
        employee.days_taken += leave_request.working_days
        employee.save()

        self._notifier.notify(employee, "Votre demande de congés est approuvée.")
        return ApprovalResult.APPROVED

    def _compute_balance(self, employee: Employee) -> float:
        contract_type = ContractType(employee.contract_type)
        policy = self._policies.policy_for(contract_type)
        return policy.compute_entitlement(employee, self._today()) - employee.days_taken


    @transaction.atomic
    def create(self, employee_id: int, start_date: date, end_date: date) -> LeaveRequest | None:
        employee = Employee.objects.filter(pk=employee_id).first()
        
        
        if employee is None:
            return None


        return LeaveRequest.objects.create(
            employee=employee,
            start_date=start_date,
            end_date=end_date,
            working_days=count_working_days(start_date, end_date),
            status=LeaveStatus.PENDING,
    )