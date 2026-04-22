from src.models.account import Account
from src.models.address import Address
from src.models.apartment import Apartment
from src.models.attachment import Attachment
from src.models.audit_log import AuditLog
from src.models.base import Base
from src.models.building import Building
from src.models.complaint import Complaint
from src.models.deposit import Deposit
from src.models.early_termination_request import EarlyTerminationRequest
from src.models.employee import Employee
from src.models.employee_account import EmployeeAccount
from src.models.employee_role_assignment import EmployeeRoleAssignment
from src.models.invoice import Invoice
from src.models.issue import Issue
from src.models.late_payment_event import LatePaymentEvent
from src.models.lease_agreement import LeaseAgreement
from src.models.lease_attachment import LeaseAttachment
from src.models.lease_change_request import LeaseChangeRequest
from src.models.lease_tenant import LeaseTenant
from src.models.notification import Notification
from src.models.notification_invoice import NotificationInvoice
from src.models.notification_issue import NotificationIssue
from src.models.notification_recipient import NotificationRecipient
from src.models.office import Office
from src.models.payment import Payment
from src.models.right_to_rent_check import RightToRentCheck
from src.models.right_to_rent_evidence import RightToRentEvidence
from src.models.role import Role
from src.models.tenant import Tenant
from src.models.tenant_account import TenantAccount
from src.models.tenant_application import TenantApplication
from src.models.tenant_info import TenantInfo
from src.models.unit_type import UnitType
from src.models.work_log import WorkLog
from src.models.work_order import WorkOrder

# Backward-compatible aliases used in existing modules.
Lease = LeaseAgreement
User = Account

__all__ = [
    "Account",
    "Address",
    "Apartment",
    "Attachment",
    "AuditLog",
    "Base",
    "Building",
    "Complaint",
    "Deposit",
    "EarlyTerminationRequest",
    "Employee",
    "EmployeeAccount",
    "EmployeeRoleAssignment",
    "Invoice",
    "Issue",
    "LatePaymentEvent",
    "Lease",
    "LeaseAgreement",
    "LeaseAttachment",
    "LeaseChangeRequest",
    "LeaseTenant",
    "Notification",
    "NotificationInvoice",
    "NotificationIssue",
    "NotificationRecipient",
    "Office",
    "Payment",
    "RightToRentCheck",
    "RightToRentEvidence",
    "Role",
    "Tenant",
    "TenantAccount",
    "TenantApplication",
    "TenantInfo",
    "UnitType",
    "User",
    "WorkLog",
    "WorkOrder",
]
