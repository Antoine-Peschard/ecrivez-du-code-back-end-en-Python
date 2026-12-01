import math
from typing import assert_never

from django.http import JsonResponse
from .composition import build_leave_service
from .services import ApprovalResult


def balance(request):
    # Contrat de l’API inchangé jusqu’au chapitre 5.
    employee_id = request.GET.get("employeeId", "")
    result = None
    if employee_id.isdigit():
        result = build_leave_service().get_balance(int(employee_id))
    if result is None:
        return JsonResponse({"error": "Employee not found"})
    return JsonResponse({"employeeId": int(employee_id), "balance": result})


def approve(request):
    request_id = request.GET.get("id", "")
    if not request_id.isdigit():
        return JsonResponse({"error": "Invalid id"})

    match build_leave_service().approve(int(request_id)):
        case ApprovalResult.APPROVED:
            return JsonResponse({"status": "Approved"})
        case ApprovalResult.INSUFFICIENT_BALANCE:
            return JsonResponse({"status": "Refused", "message": "Insufficient balance"})
        case ApprovalResult.NOT_FOUND:
            return JsonResponse({"error": "Leave request not found"})
        case unreachable:
            assert_never(unreachable)