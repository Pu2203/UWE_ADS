"""Seed demo accounts and test data."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.security import hash_password, hash_ni_number, encode_ni_number
from src.database.session_manager import get_session
from sqlalchemy import text


def main():
    pw = hash_password("Pass@123")

    with get_session() as session:
        # Address + Office
        session.execute(text(
            "INSERT IGNORE INTO address (id, line1, city, postcode) "
            "VALUES (1, '10 Temple Way', 'Bristol', 'BS1 6DG')"
        ))
        session.execute(text(
            "INSERT IGNORE INTO office (id, address_id, name) "
            "VALUES (1, 1, 'Bristol Office')"
        ))

        # Employees
        for eid, code, fname, lname, email in [
            (2, 'EMP002', 'Front', 'Desk', 'frontdesk@paragon.local'),
            (3, 'EMP003', 'Finance', 'Mgr', 'finance@paragon.local'),
            (4, 'EMP004', 'Maint', 'Staff', 'maintenance@paragon.local'),
            (5, 'EMP005', 'Site', 'Mgr', 'manager@paragon.local'),
        ]:
            session.execute(text(
                "INSERT IGNORE INTO employee (id, office_id, employee_code, first_name, last_name, email, hired_at) "
                "VALUES (:id, 1, :code, :fn, :ln, :email, '2024-01-01')"
            ), {"id": eid, "code": code, "fn": fname, "ln": lname, "email": email})

        # Accounts
        for acc_id, username in [(12, 'frontdesk'), (13, 'finance'), (14, 'maintenance'), (15, 'manager')]:
            session.execute(text(
                "INSERT IGNORE INTO account (id, username, password_hash, account_type, status) "
                "VALUES (:id, :u, :pw, 'EMPLOYEE', 'ACTIVE')"
            ), {"id": acc_id, "u": username, "pw": pw})

        # Link accounts to employees
        for acc_id, emp_id in [(12, 2), (13, 3), (14, 4), (15, 5)]:
            session.execute(text(
                "INSERT IGNORE INTO employee_account (account_id, employee_id) "
                "VALUES (:a, :e)"
            ), {"a": acc_id, "e": emp_id})

        # Assign roles
        for emp_id, role in [(2, 'FRONT_DESK'), (3, 'FINANCE'), (4, 'MAINTENANCE'), (5, 'MANAGER')]:
            session.execute(text(
                "INSERT IGNORE INTO employee_role_assignment (employee_id, role_id, office_id) "
                "VALUES (:e, (SELECT id FROM role WHERE code = :r), 1)"
            ), {"e": emp_id, "r": role})

        # Sample tenants
        for tid, fn, ln, email, phone, ni, dob, occ in [
            (1, 'Alice', 'Johnson', 'alice.j@gmail.com', '07123456789', 'AB123456C', '1995-03-20', 'Teacher'),
            (2, 'Bob', 'Williams', 'bob.w@outlook.com', '07987654321', 'CD654321B', '1990-08-10', 'Plumber'),
            (3, 'Carol', 'Davis', 'carol.d@yahoo.com', '07555666777', 'EF789012A', '1988-12-01', 'Nurse'),
        ]:
            session.execute(text(
                "INSERT IGNORE INTO tenant (id, created_by_employee_id, status) VALUES (:id, 2, 'ACTIVE')"
            ), {"id": tid})
            session.execute(text(
                "INSERT IGNORE INTO tenant_profile (tenant_id, first_name, last_name, email, phone, "
                "ni_cipher, ni_hash, dob, occupation) "
                "VALUES (:tid, :fn, :ln, :email, :phone, :nic, :nih, :dob, :occ)"
            ), {
                "tid": tid, "fn": fn, "ln": ln, "email": email, "phone": phone,
                "nic": encode_ni_number(ni), "nih": hash_ni_number(ni), "dob": dob, "occ": occ,
            })

        # Sample complaints
        for cid, tid, desc, sub, status in [
            (1, 1, 'Noisy neighbours on weekends.', '2025-03-15', 'OPEN'),
            (2, 2, 'Heating stopped working.', '2025-03-20', 'IN_PROGRESS'),
            (3, 1, 'Front door lock broken.', '2025-04-01', 'RESOLVED'),
        ]:
            session.execute(text(
                "INSERT IGNORE INTO complaint (id, tenant_id, description, date_submitted, complaint_status) "
                "VALUES (:id, :tid, :desc, :sub, :st)"
            ), {"id": cid, "tid": tid, "desc": desc, "sub": sub, "st": status})

    print("Done! Accounts created:")
    print("  frontdesk / Pass@123")
    print("  finance / Pass@123")
    print("  maintenance / Pass@123")
    print("  manager / Pass@123")
    print("3 tenants + 3 complaints seeded.")


if __name__ == "__main__":
    main()