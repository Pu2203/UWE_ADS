from src.models.account import Account
from src.models.address import Address
from src.models.apartment import Apartment
from src.models.audit_log import AuditLog
from src.models.deposit import Deposit
from src.models.employee import Employee
from src.models.employee_account import EmployeeAccount
from src.models.employee_role_assignment import EmployeeRoleAssignment
from src.models.invoice import Invoice
from src.models.late_payment_event import LatePaymentEvent
from src.models.lease_agreement import LeaseAgreement
from src.models.lease_change_request import LeaseChangeRequest
from src.models.lease_tenant import LeaseTenant
from src.models.notification import Notification
from src.models.office import Office
from src.models.payment import Payment
from src.models.role import Role
from src.models.tenant import Tenant

# Backward-compatible aliases used in existing modules.
Lease = LeaseAgreement
User = Account

__all__ = [
    "Account",
    "Address",
    "Apartment",
    "AuditLog",
    "Deposit",
    "Employee",
    "EmployeeAccount",
    "EmployeeRoleAssignment",
    "Invoice",
    "LatePaymentEvent",
    "Lease",
    "LeaseAgreement",
    "LeaseChangeRequest",
    "LeaseTenant",
    "Notification",
    "Office",
    "Payment",
    "Role",
    "Tenant",
    "User",
]
