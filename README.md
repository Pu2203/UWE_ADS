# Paragon Apartment Management System (PAMS)
**Module:** UFCF8S-30-2 Advanced Software Development (2025–26)
**Assessment:** Portfolio & Viva/Demo — Group Project
**Tech stack:** Python 3 · PySide6 (desktop GUI) · SQLAlchemy · MySQL (PyMySQL) · bcrypt · pytest

This README documents the work breakdown for **Element 2 (System Development)**. Quang has already completed the project scaffolding and design artefacts, and is also taking Login + Apartment for Element 2. The remaining work is split into four balanced slices so each member owns a full vertical (service → repository → controller → views → tests).

---

## Project repository layout

```
UWE_ADS/
├── .gitignore
├── LICENSE
├── README.md
├── requirement.md
├── requirements.txt
├── pytest.ini
├── run_tests.py
├── main.py
├── database/
│   ├── schema.sql
│   ├── send_data.py
│   └── dumps/
│       └── pams_dump.sql
├── docs/
│   └── user_guide/
│       ├── demo_accounts.txt
│       ├── installation.txt
│       └── startup_guide.txt
├── scripts/
│   ├── backup_database.py
│   ├── export_reports.py
│   ├── generate_demo_data.py
│   └── seed_mock_data.py
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── config.py
│   │   ├── constants.py
│   │   ├── enums.py
│   │   ├── exceptions.py
│   │   ├── logger.py
│   │   ├── security.py
│   │   ├── session_state.py
│   │   ├── utils.py
│   │   └── validators.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── init_db.py
│   │   └── session_manager.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── apartment.py
│   │   ├── audit_log.py
│   │   ├── base.py
│   │   ├── city.py
│   │   ├── complaint.py
│   │   ├── invoice.py
│   │   ├── lease.py
│   │   ├── maintenance_request.py
│   │   ├── notification.py
│   │   ├── office.py
│   │   ├── payment.py
│   │   ├── report_record.py
│   │   ├── role.py
│   │   ├── tenant.py
│   │   └── user.py
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── apartment_repository.py
│   │   ├── base_repository.py
│   │   ├── complaint_repository.py
│   │   ├── invoice_repository.py
│   │   ├── lease_repository.py
│   │   ├── maintenance_repository.py
│   │   ├── payment_repository.py
│   │   ├── report_repository.py
│   │   ├── tenant_repository.py
│   │   └── user_repository.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── apartment_service.py
│   │   ├── audit_service.py
│   │   ├── auth_service.py
│   │   ├── billing_service.py
│   │   ├── complaint_service.py
│   │   ├── lease_service.py
│   │   ├── maintenance_service.py
│   │   ├── notification_service.py
│   │   ├── payment_service.py
│   │   ├── report_service.py
│   │   ├── tenant_service.py
│   │   └── user_service.py
│   ├── controllers/
│   │   ├── __init__.py
│   │   ├── apartment_controller.py
│   │   ├── complaint_controller.py
│   │   ├── dashboard_controller.py
│   │   ├── lease_controller.py
│   │   ├── login_controller.py
│   │   ├── maintenance_controller.py
│   │   ├── payment_controller.py
│   │   ├── report_controller.py
│   │   ├── tenant_controller.py
│   │   └── user_management_controller.py
│   ├── presenters/
│   │   ├── payment_presenter.py
│   │   ├── report_presenter.py
│   │   └── tenant_presenter.py
│   └── views/
│       ├── __init__.py
│       ├── dashboard_view.py
│       ├── login_view.py
│       ├── main_window.py
│       ├── apartment/
│       │   ├── apartment_detail_view.py
│       │   ├── apartment_form_view.py
│       │   └── apartment_list_view.py
│       ├── complaint/
│       │   └── complaint_list_view.py
│       ├── lease/
│       │   ├── lease_form_view.py
│       │   └── lease_list_view.py
│       ├── maintenance/
│       │   ├── maintenance_form_view.py
│       │   ├── maintenance_list_view.py
│       │   └── maintenance_schedule_view.py
│       ├── payment/
│       │   ├── invoice_view.py
│       │   ├── payment_list_view.py
│       │   └── receipt_view.py
│       ├── reports/
│       │   ├── finance_report_view.py
│       │   ├── maintenance_cost_report_view.py
│       │   └── occupancy_report_view.py
│       ├── tenent/
│       │   ├── tenant_detail_view.py
│       │   ├── tenant_form_view.py
│       │   └── tenant_list_view.py
│       └── widgets/
│           ├── message_dialog.py
│           ├── pagination_widget.py
│           ├── search_bar.py
│           └── table_widget.py
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_apartment_service.py
    │   ├── test_auth_service.py
    │   ├── test_lease_service.py
    │   ├── test_maintenance_service.py
    │   ├── test_payment_service.py
    │   ├── test_report_service.py
    │   ├── test_tenant_service.py
    │   └── test_validators.py
    ├── integration/
    │   ├── test_lease_termination_flow.py
    │   ├── test_maintenance_resolution_flow.py
    │   ├── test_payment_workflow.py
    │   └── test_tenant_repository.py
    ├── gui/
    │   ├── test_add_tenant_gui.py
    │   ├── test_generate_report_gui.py
    │   └── test_login_gui.py
    └── manual/
        └── manual_test_cases.xlsx
```

---

## Contribution table

| Member | Services | Repositories | Controllers / Presenters | Views | Tests (3 each) | Cross-cutting |
|---|---|---|---|---|---|---|
| **Quang** | `auth_service`, `user_service` *(login and User Management)*, `apartment_service` | `apartment_repository` | `login_controller`, `apartment_controller` | `login_view`, `apartment/` (list, form, detail) | `test_auth_service` (unit), `test_apartment_service` (unit), `test_login_gui` (GUI) | `core/security.py` (bcrypt), `session_state.py` — login/session foundation |
| **Aceline** | `tenant_service`, `complaint_service` | `tenant_repository`, `complaint_repository` | `tenant_controller`, `complaint_controller`, `tenant_presenter` | `tenent/` (list, form, detail), `complaint/complaint_list_view` | `test_tenant_service` (unit), `test_validators` (unit), `test_add_tenant_gui` (GUI) | `core/validators.py` — NI / email / phone / date helpers used by everyone |
| **Suyog** | `lease_service`, `maintenance_service` | `lease_repository`, `maintenance_repository` | `lease_controller`, `maintenance_controller` | `lease/` (list, form), `maintenance/` (list, form, schedule) | `test_lease_service` (unit), `test_maintenance_service` (unit), `test_lease_termination_flow` (integration) | Early-termination rule (1-month notice, 5% penalty); worker scheduling |
| **Onel** | `payment_service`, `billing_service`, `notification_service` | `payment_repository`, `invoice_repository` | `payment_controller`, `payment_presenter` | `payment/` (payment list, invoice, receipt) | `test_payment_service` (unit), `test_payment_workflow` (integration), `test_tenant_repository` (integration) | Notification API — called by M3 on maintenance scheduling and by M4 on late payments |
| **Sadhman** | `report_service`, `audit_service` | `report_repository` | `report_controller`, `report_presenter`, `user_management_controller`, `dashboard_controller` | `reports/` (occupancy, finance, maintenance-cost), `dashboard_view`, `main_window` | `test_report_service` (unit), `test_generate_report_gui` (GUI), `test_maintenance_resolution_flow` (integration) | RBAC decorator in `core/security.py` applied across all controllers; `AuditLog` hooks on every write; **Agile / methodology PDF** |

**Testing balance:** 15 test files split 3 per member. Each person writes both code and tests for their own modules, plus at least one integration or GUI test that exercises a workflow touching their domain. Nobody is on implementation-only or testing-only duty.

**Critical-path order:** Quang first → M2/M3/M4 in parallel → M5 integrates last (RBAC + audit hooks touch every service).

---

## Ground rules

- **Branches:** `feature/<member>-<module>` off `main`, PR when ready.
- **Commits:** small, frequent, tagged e.g. `[M3][maint] add worker assignment`. The Git history *is* the contribution evidence the brief asks for.
- **Every `.py` file** gets the author's student ID + name in a header comment (required by the brief).
- **Integration week:** last week before submission — freeze features, M5 wires RBAC/audit into everyone's controllers, all members help fix merge issues.

## Running the project

```bash
pip install -r requirements.txt
mysql -u root -p < database/schema.sql
python scripts/seed_mock_data.py
python main.py
```

Demo accounts: see `docs/user_guide/demo_accounts.txt`.
