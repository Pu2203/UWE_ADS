from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import make_url

from src.core.config import load_config
from src.core.security import hash_password
from src.database.connection import create_db_engine
from src.database.session_manager import get_engine
from src.database.session_manager import get_session
from src.models import Base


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
            connection.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{database_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
                )
            )
            connection.commit()
    finally:
        server_engine.dispose()


def init_db() -> None:
    """Initialize the database from SQLAlchemy ORM models."""
    ensure_database_exists()
    engine = get_engine()
    Base.metadata.create_all(bind=engine)


def seed_data() -> None:
    """Insert idempotent baseline records required by the application runtime."""
    with get_session() as session:
        session.execute(
            text(
                "INSERT INTO address (line1, line2, city, country, postal_code) "
                "SELECT :line1, NULL, :city, 'United Kingdom', :postal_code "
                "WHERE NOT EXISTS (SELECT 1 FROM address WHERE line1 = :line1 AND city = :city)"
            ),
            {"line1": "1 Temple Quay", "city": "Bristol", "postal_code": "BS1 6DG"},
        )

        address_id = session.execute(
            text("SELECT id FROM address WHERE line1 = :line1 AND city = :city ORDER BY id LIMIT 1"),
            {"line1": "1 Temple Quay", "city": "Bristol"},
        ).scalar_one()

        session.execute(
            text(
                "INSERT INTO office (address_id, name, phone, email, is_active) "
                "SELECT :address_id, :name, :phone, :email, TRUE "
                "WHERE NOT EXISTS (SELECT 1 FROM office WHERE name = :name)"
            ),
            {
                "address_id": int(address_id),
                "name": "Head Office",
                "phone": "+44 117 000 0000",
                "email": "office@paragon.local",
            },
        )

        office_id = session.execute(
            text("SELECT id FROM office WHERE name = :name ORDER BY id LIMIT 1"),
            {"name": "Head Office"},
        ).scalar_one()

        unit_types = [
            ("STUDIO", "Studio apartment"),
            ("ONE_BED", "1 bedroom apartment"),
            ("TWO_BED", "2 bedroom apartment"),
            ("THREE_BED", "3 bedroom apartment"),
            ("PENTHOUSE", "Penthouse apartment"),
        ]
        for code, description in unit_types:
            session.execute(
                text(
                    "INSERT INTO unit_type (code, description) "
                    "SELECT :code, :description "
                    "WHERE NOT EXISTS (SELECT 1 FROM unit_type WHERE code = :code)"
                ),
                {"code": code, "description": description},
            )

        session.execute(
            text(
                "INSERT INTO building (office_id, address_id, building_name) "
                "SELECT :office_id, :address_id, :building_name "
                "WHERE NOT EXISTS ("
                "SELECT 1 FROM building WHERE office_id = :office_id AND address_id = :address_id AND building_name = :building_name"
                ")"
            ),
            {
                "office_id": int(office_id),
                "address_id": int(address_id),
                "building_name": "Paragon Heights",
            },
        )

        building_id = session.execute(
            text(
                "SELECT id FROM building "
                "WHERE office_id = :office_id AND address_id = :address_id AND building_name = :building_name "
                "ORDER BY id LIMIT 1"
            ),
            {
                "office_id": int(office_id),
                "address_id": int(address_id),
                "building_name": "Paragon Heights",
            },
        ).scalar_one()

        two_bed_id = session.execute(
            text("SELECT id FROM unit_type WHERE code = 'TWO_BED' LIMIT 1")
        ).scalar_one()

        session.execute(
            text(
                "INSERT INTO apartment_unit "
                "(building_id, unit_type_id, unit_number, floor, rooms, square_feet, monthly_rent, status) "
                "SELECT :building_id, :unit_type_id, :unit_number, :floor, :rooms, :square_feet, :monthly_rent, :status "
                "WHERE NOT EXISTS ("
                "SELECT 1 FROM apartment_unit WHERE building_id = :building_id AND unit_number = :unit_number"
                ")"
            ),
            {
                "building_id": int(building_id),
                "unit_type_id": int(two_bed_id),
                "unit_number": "A-101",
                "floor": 1,
                "rooms": 2,
                "square_feet": 780,
                "monthly_rent": 1200.00,
                "status": "AVAILABLE",
            },
        )

        admin_password_hash = hash_password("Admin@123")
        session.execute(
            text(
                "INSERT INTO account (username, password_hash, account_type, status) "
                "SELECT :username, :password_hash, 'EMPLOYEE', 'ACTIVE' "
                "WHERE NOT EXISTS (SELECT 1 FROM account WHERE username = :username)"
            ),
            {"username": "admin", "password_hash": admin_password_hash},
        )

        account_id = session.execute(
            text("SELECT id FROM account WHERE username = :username ORDER BY id LIMIT 1"),
            {"username": "admin"},
        ).scalar_one()

        session.execute(
            text(
                "INSERT INTO employee "
                "(office_id, employee_code, first_name, last_name, email, phone, job_title, employment_status, hired_at) "
                "SELECT :office_id, :employee_code, :first_name, :last_name, :email, :phone, :job_title, 'ACTIVE', CURRENT_DATE "
                "WHERE NOT EXISTS (SELECT 1 FROM employee WHERE employee_code = :employee_code)"
            ),
            {
                "office_id": int(office_id),
                "employee_code": "EMP-ADMIN-001",
                "first_name": "System",
                "last_name": "Admin",
                "email": "admin@paragon.local",
                "phone": "+44 117 000 1111",
                "job_title": "Administrator",
            },
        )

        employee_id = session.execute(
            text("SELECT id FROM employee WHERE employee_code = :employee_code ORDER BY id LIMIT 1"),
            {"employee_code": "EMP-ADMIN-001"},
        ).scalar_one()

        session.execute(
            text(
                "INSERT INTO employee_account (account_id, employee_id) "
                "SELECT :account_id, :employee_id "
                "WHERE NOT EXISTS (SELECT 1 FROM employee_account WHERE account_id = :account_id)"
            ),
            {"account_id": int(account_id), "employee_id": int(employee_id)},
        )

        admin_role_id = session.execute(
            text("SELECT id FROM role WHERE code = 'ADMIN' ORDER BY id LIMIT 1")
        ).scalar_one()

        session.execute(
            text(
                "INSERT INTO employee_role_assignment (employee_id, role_id, office_id) "
                "SELECT :employee_id, :role_id, :office_id "
                "WHERE NOT EXISTS ("
                "SELECT 1 FROM employee_role_assignment WHERE employee_id = :employee_id AND role_id = :role_id"
                ")"
            ),
            {
                "employee_id": int(employee_id),
                "role_id": int(admin_role_id),
                "office_id": int(office_id),
            },
        )
