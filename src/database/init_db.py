"""Author: Quang - 25037726"""

from __future__ import annotations

from pathlib import Path
import re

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

OFFICE_SEEDS = [
    {
        "name": "Bristol Office",
        "line1": "1 Temple Quay",
        "city": "Bristol",
        "postcode": "BS1 6DG",
        "phone": "+44 117 000 0000",
        "email": "bristol.office@paragon.local",
    },
    {
        "name": "London Office",
        "line1": "10 Bishopsgate",
        "city": "London",
        "postcode": "EC2N 4BQ",
        "phone": "+44 20 7000 0000",
        "email": "london.office@paragon.local",
    },
    {
        "name": "Liverpool Office",
        "line1": "12 Water Street",
        "city": "Liverpool",
        "postcode": "L2 8TD",
        "phone": "+44 151 000 0000",
        "email": "liverpool.office@paragon.local",
    },
    {
        "name": "Exeter Office",
        "line1": "1 Southernhay",
        "city": "Exeter",
        "postcode": "EX1 1JG",
        "phone": "+44 1392 000 000",
        "email": "exeter.office@paragon.local",
    },
]

MANAGER_ACCOUNT_SEEDS = [
    {
        "username": "manager_bristol",
        "employee_code": "EMP-MANAGER-BRS-001",
        "first_name": "Bristol",
        "last_name": "Manager",
        "email": "manager.bristol@paragon.local",
        "phone": "+44 117 000 2001",
        "office_name": "Bristol Office",
    },
    {
        "username": "manager_london",
        "employee_code": "EMP-MANAGER-LON-001",
        "first_name": "London",
        "last_name": "Manager",
        "email": "manager.london@paragon.local",
        "phone": "+44 20 7000 2001",
        "office_name": "London Office",
    },
    {
        "username": "manager_liverpool",
        "employee_code": "EMP-MANAGER-LIV-001",
        "first_name": "Liverpool",
        "last_name": "Manager",
        "email": "manager.liverpool@paragon.local",
        "phone": "+44 151 000 2001",
        "office_name": "Liverpool Office",
    },
    {
        "username": "manager_exeter",
        "employee_code": "EMP-MANAGER-EXT-001",
        "first_name": "Exeter",
        "last_name": "Manager",
        "email": "manager.exeter@paragon.local",
        "phone": "+44 1392 000 2001",
        "office_name": "Exeter Office",
    },
]

ROLE_EMAIL_PREFIXES = {
    "ADMIN": "admin",
    "MANAGER": "manager",
    "FRONT_DESK": "frontdesk",
    "FINANCE": "finance",
    "MAINTENANCE": "maintenance",
}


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

        has_personal_email_column = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND column_name = 'personal_email'"
                )
            ).scalar_one()
        )
        if not has_personal_email_column:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD COLUMN personal_email VARCHAR(150) NULL AFTER last_name"
                )
            )

        has_business_email_column = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND column_name = 'business_email'"
                )
            ).scalar_one()
        )
        if not has_business_email_column:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD COLUMN business_email VARCHAR(150) NULL AFTER personal_email"
                )
            )

        has_ni_cipher_column = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND column_name = 'ni_cipher'"
                )
            ).scalar_one()
        )
        if not has_ni_cipher_column:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD COLUMN ni_cipher VARBINARY(255) NULL AFTER phone"
                )
            )

        has_ni_hash_column = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND column_name = 'ni_hash'"
                )
            ).scalar_one()
        )
        if not has_ni_hash_column:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD COLUMN ni_hash BINARY(32) NULL AFTER ni_cipher"
                )
            )

        has_legacy_email_column = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND column_name = 'email'"
                )
            ).scalar_one()
        )
        if has_legacy_email_column:
            connection.execute(
                text(
                    "UPDATE employee "
                    "SET personal_email = email "
                    "WHERE personal_email IS NULL "
                    "AND email IS NOT NULL"
                )
            )

        has_personal_email_index = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.statistics "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND index_name = 'uq_employee_personal_email'"
                )
            ).scalar_one()
        )
        if not has_personal_email_index:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD UNIQUE KEY uq_employee_personal_email (personal_email)"
                )
            )

        has_business_email_index = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.statistics "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND index_name = 'uq_employee_business_email'"
                )
            ).scalar_one()
        )
        if not has_business_email_index:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD UNIQUE KEY uq_employee_business_email (business_email)"
                )
            )

        has_ni_hash_index = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.statistics "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'employee' "
                    "AND index_name = 'uq_employee_ni_hash'"
                )
            ).scalar_one()
        )
        if not has_ni_hash_index:
            connection.execute(
                text(
                    "ALTER TABLE employee "
                    "ADD UNIQUE KEY uq_employee_ni_hash (ni_hash)"
                )
            )

        has_lease_tenant_table = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.tables "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'lease_tenant'"
                )
            ).scalar_one()
        )
        if not has_lease_tenant_table:
            connection.execute(
                text(
                    "CREATE TABLE lease_tenant ("
                    "id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, "
                    "lease_id BIGINT UNSIGNED NOT NULL, "
                    "tenant_id BIGINT UNSIGNED NOT NULL, "
                    "is_lead_tenant BOOLEAN NOT NULL DEFAULT FALSE, "
                    "rent_share DECIMAL(10,2) NULL, "
                    "created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                    "CONSTRAINT fk_lease_tenant_lease "
                    "FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE, "
                    "CONSTRAINT fk_lease_tenant_tenant "
                    "FOREIGN KEY (tenant_id) REFERENCES tenant(id), "
                    "CONSTRAINT uq_lease_tenant UNIQUE (lease_id, tenant_id)"
                    ") ENGINE=InnoDB"
                )
            )

        has_lease_change_request_table = bool(
            connection.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.tables "
                    "WHERE table_schema = DATABASE() "
                    "AND table_name = 'lease_change_request'"
                )
            ).scalar_one()
        )
        if not has_lease_change_request_table:
            connection.execute(
                text(
                    "CREATE TABLE lease_change_request ("
                    "id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, "
                    "lease_id BIGINT UNSIGNED NOT NULL, "
                    "tenant_id BIGINT UNSIGNED NOT NULL, "
                    "request_type ENUM('WHOLE_TERMINATION', 'TENANT_WITHDRAWAL_REPLACEMENT_REQUIRED') NOT NULL, "
                    "request_status ENUM('REQUESTED', 'APPROVED', 'REJECTED', 'FULFILLED') NOT NULL DEFAULT 'REQUESTED', "
                    "proposed_move_out_date DATE NULL, "
                    "approved_by_employee_id BIGINT UNSIGNED NULL, "
                    "notes TEXT NULL, "
                    "created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                    "updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, "
                    "CONSTRAINT fk_lease_change_request_lease "
                    "FOREIGN KEY (lease_id) REFERENCES lease_agreement(id) ON DELETE CASCADE, "
                    "CONSTRAINT fk_lease_change_request_tenant "
                    "FOREIGN KEY (tenant_id) REFERENCES tenant(id), "
                    "CONSTRAINT fk_lease_change_request_employee "
                    "FOREIGN KEY (approved_by_employee_id) REFERENCES employee(id)"
                    ") ENGINE=InnoDB"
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

        office_ids_by_name: dict[str, int] = {}
        office_cities_by_name = {seed["name"]: seed["city"] for seed in OFFICE_SEEDS}
        for office_seed in OFFICE_SEEDS:
            session.execute(
                text(
                    "INSERT INTO address (line1, line2, city, postcode, country) "
                    "SELECT :line1, NULL, :city, :postcode, 'United Kingdom' "
                    "WHERE NOT EXISTS ("
                    "SELECT 1 FROM address WHERE line1 = :line1 AND city = :city AND postcode = :postcode"
                    ")"
                ),
                {
                    "line1": office_seed["line1"],
                    "city": office_seed["city"],
                    "postcode": office_seed["postcode"],
                },
            )
            seeded_address_id = session.execute(
                text(
                    "SELECT id FROM address "
                    "WHERE line1 = :line1 AND city = :city AND postcode = :postcode "
                    "ORDER BY id LIMIT 1"
                ),
                {
                    "line1": office_seed["line1"],
                    "city": office_seed["city"],
                    "postcode": office_seed["postcode"],
                },
            ).scalar_one()
            session.execute(
                text(
                    "INSERT INTO office (address_id, name, phone, email, is_active) "
                    "SELECT :address_id, :name, :phone, :email, TRUE "
                    "WHERE NOT EXISTS (SELECT 1 FROM office WHERE name = :name)"
                ),
                {
                    "address_id": int(seeded_address_id),
                    "name": office_seed["name"],
                    "phone": office_seed["phone"],
                    "email": office_seed["email"],
                },
            )
            seeded_office_id = session.execute(
                text("SELECT id FROM office WHERE name = :name ORDER BY id LIMIT 1"),
                {"name": office_seed["name"]},
            ).scalar_one()
            office_ids_by_name[office_seed["name"]] = int(seeded_office_id)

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

        apartment_count = int(
            session.execute(text("SELECT COUNT(*) FROM apartment")).scalar_one()
        )
        if apartment_count == 0:
            session.execute(
                text(
                    "INSERT INTO apartment "
                    "(building_id, apartment_number, apartment_type_id, bedrooms, bathrooms, floor, furnishing_type, parking_type, council_tax_band, square_feet, max_tenants, is_student_only, occupancy_status, monthly_rent, description) "
                    "VALUES (:building_id, :apartment_number, :apartment_type_id, :bedrooms, :bathrooms, :floor, :furnishing_type, :parking_type, :council_tax_band, :square_feet, :max_tenants, :is_student_only, :occupancy_status, :monthly_rent, :description)"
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
                "(office_id, employee_code, first_name, last_name, personal_email, business_email, phone, job_title, employment_status, hired_at) "
                "SELECT :office_id, :employee_code, :first_name, :last_name, :personal_email, :business_email, :phone, :job_title, 'ACTIVE', CURRENT_DATE "
                "WHERE NOT EXISTS (SELECT 1 FROM employee WHERE employee_code = :employee_code)"
            ),
            {
                "office_id": int(office_id),
                "employee_code": "EMP-ADMIN-001",
                "first_name": "System",
                "last_name": "Admin",
                "personal_email": "admin@paragon.local",
                "business_email": "admin1.admin@paragonBristol.com",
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
        manager_role_id = session.execute(
            text("SELECT id FROM role WHERE code = 'MANAGER' ORDER BY id LIMIT 1")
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

        manager_password_hash = hash_password("Manager@123")
        for index, manager_seed in enumerate(MANAGER_ACCOUNT_SEEDS, start=1):
            manager_office_id = office_ids_by_name.get(manager_seed["office_name"])
            if manager_office_id is None:
                continue

            session.execute(
                text(
                    "INSERT INTO account (username, password_hash, account_type, status) "
                    "SELECT :username, :password_hash, 'EMPLOYEE', 'ACTIVE' "
                    "WHERE NOT EXISTS (SELECT 1 FROM account WHERE username = :username)"
                ),
                {
                    "username": manager_seed["username"],
                    "password_hash": manager_password_hash,
                },
            )

            manager_account_id = session.execute(
                text("SELECT id FROM account WHERE username = :username ORDER BY id LIMIT 1"),
                {"username": manager_seed["username"]},
            ).scalar_one()

            session.execute(
                text(
                    "INSERT INTO employee "
                    "(office_id, employee_code, first_name, last_name, personal_email, business_email, phone, job_title, employment_status, hired_at) "
                    "SELECT :office_id, :employee_code, :first_name, :last_name, :personal_email, :business_email, :phone, :job_title, 'ACTIVE', CURRENT_DATE "
                    "WHERE NOT EXISTS (SELECT 1 FROM employee WHERE employee_code = :employee_code)"
                ),
                {
                    "office_id": int(manager_office_id),
                    "employee_code": manager_seed["employee_code"],
                    "first_name": manager_seed["first_name"],
                    "last_name": manager_seed["last_name"],
                    "personal_email": manager_seed["email"],
                    "business_email": (
                        f"manager{index}.manager@paragon"
                        f"{_normalize_business_email_city(office_cities_by_name.get(manager_seed['office_name']))}.com"
                    ),
                    "phone": manager_seed["phone"],
                    "job_title": "Office Manager",
                },
            )

            manager_employee_id = session.execute(
                text("SELECT id FROM employee WHERE employee_code = :employee_code ORDER BY id LIMIT 1"),
                {"employee_code": manager_seed["employee_code"]},
            ).scalar_one()

            session.execute(
                text(
                    "INSERT INTO employee_account (account_id, employee_id) "
                    "SELECT :account_id, :employee_id "
                    "WHERE NOT EXISTS (SELECT 1 FROM employee_account WHERE account_id = :account_id)"
                ),
                {
                    "account_id": int(manager_account_id),
                    "employee_id": int(manager_employee_id),
                },
            )

            session.execute(
                text(
                    "INSERT INTO employee_role_assignment (employee_id, role_id, office_id) "
                    "SELECT :employee_id, :role_id, :office_id "
                    "WHERE NOT EXISTS ("
                    "SELECT 1 FROM employee_role_assignment WHERE employee_id = :employee_id AND role_id = :role_id AND office_id = :office_id"
                    ")"
                ),
                {
                    "employee_id": int(manager_employee_id),
                    "role_id": int(manager_role_id),
                    "office_id": int(manager_office_id),
                },
            )

        _backfill_missing_business_emails(session)


def _backfill_missing_business_emails(session: object) -> None:
    rows = session.execute(
        text(
            "SELECT e.id AS employee_id, e.last_name, r.code AS role_code, adr.city AS city_name "
            "FROM employee e "
            "JOIN employee_role_assignment era ON era.employee_id = e.id "
            "JOIN role r ON r.id = era.role_id "
            "LEFT JOIN office o ON o.id = e.office_id "
            "LEFT JOIN address adr ON adr.id = o.address_id "
            "WHERE e.business_email IS NULL "
            "ORDER BY r.code, e.id"
        )
    ).all()
    for row in rows:
        business_email = _generate_role_business_email(
            session=session,
            role_code=str(row.role_code),
            last_name=str(row.last_name),
            city_name=str(row.city_name) if row.city_name is not None else None,
        )
        session.execute(
            text(
                "UPDATE employee "
                "SET business_email = :business_email "
                "WHERE id = :employee_id"
            ),
            {"employee_id": int(row.employee_id), "business_email": business_email},
        )


def _generate_role_business_email(
    session: object,
    role_code: str,
    last_name: str,
    city_name: str | None,
) -> str:
    role_prefix = ROLE_EMAIL_PREFIXES.get(role_code.strip().upper(), role_code.strip().lower())
    normalized_last_name = re.sub(r"[^a-z0-9]+", "", last_name.strip().lower()) or "user"
    city_token = _normalize_business_email_city(city_name)
    rows = session.execute(
        text(
            "SELECT business_email "
            "FROM employee "
            "WHERE business_email IS NOT NULL"
        )
    ).all()
    pattern = re.compile(rf"^{re.escape(role_prefix)}(\d+)\..+@paragon(?:[a-z0-9]+)?\.com$")
    max_number = 0
    for row in rows:
        email = str(row.business_email or "").strip().lower()
        match = pattern.match(email)
        if match is None:
            continue
        max_number = max(max_number, int(match.group(1)))
    next_number = max_number + 1
    return f"{role_prefix}{next_number}.{normalized_last_name}@paragon{city_token}.com"


def _normalize_business_email_city(city_name: str | None) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", (city_name or "").strip())
    if not parts:
        return "Office"
    return "".join(part[:1].upper() + part[1:].lower() for part in parts)
