from __future__ import annotations

import os
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from src.core.config import load_config
from src.core.security import hash_password
from src.database.connection import create_db_engine
from src.database.session_manager import get_engine
from src.database.session_manager import get_session
from src.models import Apartment
from src.models import AuditLog
from src.models import Base
from src.models import City
from src.models import Complaint
from src.models import Invoice
from src.models import Lease
from src.models import MaintenanceRequest
from src.models import Office
from src.models import Payment
from src.models import Role
from src.models import Tenant
from src.models import User

# Functions to initialize the database schema and seed it with initial data.
def ensure_database_exists() -> None:
    config = load_config()
    url = make_url(config.database_url)
    if not url.drivername.startswith("mysql") or not url.database:
        return

    database_name = url.database
    server_url = url.set(database=None)
    server_engine = create_db_engine(server_url.render_as_string(hide_password=False))
    try:
        with server_engine.connect() as connection:
            connection.execute(text(f"CREATE DATABASE IF NOT EXISTS `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
            connection.commit()
    finally:
        server_engine.dispose()

# Create database tables based on ORM models
def init_db() -> None:
    """Create all database tables defined in the ORM models.

    Safe to call on startup — only creates tables that do not exist yet.
    """
    ensure_database_exists()
    engine = get_engine()
    Base.metadata.create_all(bind=engine)

# Insert initial mock data for development/testing purposes
def seed_data() -> None:
    """Insert minimal mock data for local development.

    This function is idempotent and can be safely re-run.
    """
    with get_session() as session:
        role_definitions = {
            "admin": "System administrator",
            "front-desk": "Front desk officer",
            "finance": "Finance officer",
            "maintenance": "Maintenance staff",
            "manager": "Property manager",
        }
        roles: dict[str, Role] = {}
        for role_name, role_description in role_definitions.items():
            role = session.scalar(select(Role).where(Role.name == role_name))
            if role is None:
                role = Role(name=role_name, description=role_description)
                session.add(role)
            roles[role_name] = role

        session.flush()

        city = session.scalar(select(City).where(City.name == "Bristol"))
        if city is None:
            city = City(name="Bristol", state="England", country="UK", postal_code="BS1")
            session.add(city)

        session.flush()

        office = session.scalar(select(Office).where(Office.name == "Head Office"))
        if office is None:
            office = Office(
                name="Head Office",
                address_line="1 Temple Quay",
                city_id=city.id,
                phone="+44 117 000 0000",
                email="office@paragon.local",
            )
            session.add(office)

        session.flush()

        admin_user = session.scalar(select(User).where(User.username == "admin"))
        if admin_user is None:
            admin_password = os.getenv("ADMIN_PASSWORD", "Admin@123")
            admin_user = User(
                username="admin",
                email="admin@paragon.local",
                password_hash=hash_password(admin_password),
                is_active=True,
                role_id=roles["admin"].id,
                office_id=office.id,
            )
            session.add(admin_user)

        demo_password = os.getenv("DEMO_USER_PASSWORD", "Pass@123")
        demo_users = [
            ("frontdesk", "frontdesk@paragon.local", "front-desk"),
            ("finance", "finance@paragon.local", "finance"),
            ("maintenance", "maintenance@paragon.local", "maintenance"),
            ("manager", "manager@paragon.local", "manager"),
        ]
        for username, email, role_name in demo_users:
            existing_user = session.scalar(select(User).where(User.username == username))
            if existing_user is None:
                session.add(
                    User(
                        username=username,
                        email=email,
                        password_hash=hash_password(demo_password),
                        is_active=True,
                        role_id=roles[role_name].id,
                        office_id=office.id,
                    )
                )

        apartment = session.scalar(select(Apartment).where(Apartment.unit_number == "A-101"))
        if apartment is None:
            apartment = Apartment(
                unit_number="A-101",
                building_name="Paragon Heights",
                address_line="10 Harbour Street",
                city_id=city.id,
                bedrooms=2,
                bathrooms=1,
                square_feet=780,
                monthly_rent=Decimal("1200.00"),
                status="occupied",
            )
            session.add(apartment)

        tenant = session.scalar(select(Tenant).where(Tenant.email == "tenant1@demo.local"))
        if tenant is None:
            tenant = Tenant(
                full_name="John Carter",
                email="tenant1@demo.local",
                phone="+44 7700 900123",
                national_id="ID-123456",
                date_of_birth=date(1995, 5, 10),
            )
            session.add(tenant)

        session.flush()

        lease = session.scalar(
            select(Lease).where(Lease.tenant_id == tenant.id, Lease.apartment_id == apartment.id)
        )
        if lease is None:
            lease = Lease(
                tenant_id=tenant.id,
                apartment_id=apartment.id,
                start_date=date.today(),
                end_date=date.today() + timedelta(days=365),
                monthly_rent=Decimal("1200.00"),
                security_deposit=Decimal("1200.00"),
                status="active",
                is_active=True,
            )
            session.add(lease)

        session.flush()

        invoice = session.scalar(select(Invoice).where(Invoice.invoice_number == "INV-0001"))
        if invoice is None:
            invoice = Invoice(
                lease_id=lease.id,
                invoice_number="INV-0001",
                issue_date=date.today(),
                due_date=date.today() + timedelta(days=7),
                amount=Decimal("1200.00"),
                status="unpaid",
            )
            session.add(invoice)

        session.flush()

        payment = session.scalar(select(Payment).where(Payment.reference_no == "PAY-0001"))
        if payment is None:
            payment = Payment(
                invoice_id=invoice.id,
                lease_id=lease.id,
                amount=Decimal("600.00"),
                payment_date=datetime.utcnow(),
                method="bank_transfer",
                reference_no="PAY-0001",
                status="completed",
            )
            session.add(payment)

        maintenance_request = session.scalar(
            select(MaintenanceRequest).where(MaintenanceRequest.title == "Leaking kitchen sink")
        )
        if maintenance_request is None:
            maintenance_request = MaintenanceRequest(
                apartment_id=apartment.id,
                tenant_id=tenant.id,
                title="Leaking kitchen sink",
                description="Water leak under sink cabinet.",
                priority="high",
                status="open",
            )
            session.add(maintenance_request)

        complaint = session.scalar(select(Complaint).where(Complaint.subject == "Noise at night"))
        if complaint is None:
            complaint = Complaint(
                tenant_id=tenant.id,
                apartment_id=apartment.id,
                subject="Noise at night",
                description="Loud noise from neighboring unit after midnight.",
                status="open",
            )
            session.add(complaint)

        audit_log = session.scalar(select(AuditLog).where(AuditLog.action == "SEED_DATA"))
        if audit_log is None:
            audit_log = AuditLog(
                user_id=admin_user.id if admin_user else None,
                action="SEED_DATA",
                entity_type="system",
                entity_id="bootstrap",
                details="Initial mock data inserted",
            )
            session.add(audit_log)
