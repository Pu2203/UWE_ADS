from __future__ import annotations

from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url

from src.core.config import load_config
from src.core.security import hash_password
from src.database.connection import create_db_engine
from src.database.session_manager import get_engine
from src.database.session_manager import get_session


SCHEMA_PATH = Path(__file__).resolve().parents[2] / "database" / "schema.sql"

ROLE_SEEDS = [
    ("FRONT_DESK", "Front Desk Staff", "Handles tenant records, complaints and apartment viewing"),
    ("FINANCE", "Financial Manager", "Handles invoices, payments and financial reports"),
    ("MAINTENANCE", "Maintenance Staff", "Handles maintenance requests, worker assignment and maintenance reports"),
    ("ADMIN", "Admin", "Manages accounts, roles and system logs"),
    ("MANAGER", "Manager", "Views summary reports across locations"),
]

APARTMENT_TYPE_SEEDS = [
    ("APARTMENT", "Apartment"),
    ("FLAT_SHARED", "Flat Shared"),
    ("FLAT", "Flat"),
    ("STUDIO", "Studio"),
]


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


def _normalize_schema_statement(raw_statement: str) -> str | None:
    lines: list[str] = []
    for line in raw_statement.splitlines():
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith("--"):
            continue
        lines.append(line)

    statement = "\n".join(lines).strip()
    if not statement:
        return None

    if statement.startswith("DROP DATABASE"):
        return None
    if statement.startswith("CREATE DATABASE"):
        return None
    if statement.startswith("USE "):
        return None
    if statement.startswith("INSERT INTO role"):
        return None

    if statement.startswith("CREATE TABLE "):
        statement = statement.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1)

    return statement


def _apply_schema() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    statements = []
    for raw_statement in schema_sql.split(";"):
        statement = _normalize_schema_statement(raw_statement)
        if statement is not None:
            statements.append(statement)

    engine = get_engine()
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))

        has_student_only_column = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'apartment' "
                    "AND column_name = 'is_student_only'"
                )
            ).scalar_one()
        )
        if not has_student_only_column:
            connection.execute(
                text(
                    "ALTER TABLE apartment "
                    "ADD COLUMN is_student_only BOOLEAN NOT NULL DEFAULT FALSE "
                    "AFTER max_tenants"
                )
            )


def init_db() -> None:
    """Initialize the database from the checked-in SQL schema."""
    ensure_database_exists()
    _apply_schema()


def seed_data() -> None:
    """Insert idempotent baseline records required by the application runtime."""
    with get_session() as session:
        session.execute(
            text(
                "INSERT INTO address (line1, line2, city, postcode, country) "
                "SELECT :line1, NULL, :city, :postcode, 'United Kingdom' "
                "WHERE NOT EXISTS ("
                "SELECT 1 FROM address WHERE line1 = :line1 AND city = :city AND postcode = :postcode"
                ")"
            ),
            {"line1": "1 Temple Quay", "city": "Bristol", "postcode": "BS1 6DG"},
        )

        address_id = session.execute(
            text(
                "SELECT id FROM address WHERE line1 = :line1 AND city = :city AND postcode = :postcode "
                "ORDER BY id LIMIT 1"
            ),
            {"line1": "1 Temple Quay", "city": "Bristol", "postcode": "BS1 6DG"},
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

        for code, name, description in ROLE_SEEDS:
            session.execute(
                text(
                    "INSERT INTO role (code, name, description) "
                    "SELECT :code, :name, :description "
                    "WHERE NOT EXISTS (SELECT 1 FROM role WHERE code = :code)"
                ),
                {"code": code, "name": name, "description": description},
            )

        for code, description in APARTMENT_TYPE_SEEDS:
            session.execute(
                text(
                    "INSERT INTO apartment_type (code, description) "
                    "SELECT :code, :description "
                    "WHERE NOT EXISTS (SELECT 1 FROM apartment_type WHERE code = :code)"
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

        apartment_type_id = session.execute(
            text("SELECT id FROM apartment_type WHERE code = 'APARTMENT' LIMIT 1")
        ).scalar_one()

        session.execute(
            text(
                "INSERT INTO apartment "
                "(building_id, apartment_number, apartment_type_id, bedrooms, bathrooms, floor, furnishing_type, parking_type, council_tax_band, square_feet, max_tenants, is_student_only, occupancy_status, monthly_rent, description) "
                "SELECT :building_id, :apartment_number, :apartment_type_id, :bedrooms, :bathrooms, :floor, :furnishing_type, :parking_type, :council_tax_band, :square_feet, :max_tenants, :is_student_only, :occupancy_status, :monthly_rent, :description "
                "WHERE NOT EXISTS ("
                "SELECT 1 FROM apartment WHERE building_id = :building_id AND apartment_number = :apartment_number"
                ")"
            ),
            {
                "building_id": int(building_id),
                "apartment_number": "A-101",
                "apartment_type_id": int(apartment_type_id),
                "bedrooms": 2,
                "bathrooms": 1,
                "floor": 1,
                "furnishing_type": "Furnished",
                "parking_type": "Allocated",
                "council_tax_band": "C",
                "square_feet": 780,
                "max_tenants": 2,
                "is_student_only": False,
                "occupancy_status": "AVAILABLE",
                "monthly_rent": 1200.00,
                "description": "Demo two-bedroom apartment",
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
