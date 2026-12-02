import math
from typing import assert_never

from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .composition import build_leave_service
from .serializers import BalanceSerializer
from .services import ApprovalResult


@api_view(["GET"])
def balance(request):
    employee_id = request.query_params.get("employeeId", "")
    result = None
    if employee_id.isdigit():
        result = build_leave_service().get_balance(int(employee_id))
    if result is None:
        return Response({"error": "Employee not found"})
    data = {"employee_id": int(employee_id), "balance": result}
    return Response(BalanceSerializer(data).data)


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
        case ApprovalResult.ALREADY_PROCESSED:
            return JsonResponse({"status": "Leave request already processed"})
        case unreachable:
            assert_never(unreachable)