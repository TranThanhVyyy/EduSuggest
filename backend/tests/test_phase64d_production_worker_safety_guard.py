"""GĐ6.4D Production Assignment Worker Safety Guard Regression Tests (14 scenarios).

Strictly isolated: NEVER writes to Production 'EduSuggest'. Uses pure guard unit checks,
real subprocess abort checks (refused BEFORE connecting/writing), and EduSuggest_phase4_test.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from config.config import get_settings
from scripts.run_assignment_worker import (
    PRODUCTION_DATABASE_NAME,
    REQUIRED_PRODUCTION_ALEMBIC_REVISION,
    authorize_database_target,
    verify_production_database_runtime,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
LAUNCHER_SCRIPT = BACKEND_DIR / "scripts" / "run_assignment_worker.py"


def _run_launcher(args: list[str], extra_env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.update(
        {
            "DEBUG": "False",
            "APP_ENV": "development",
            "AUTO_ASSIGNMENT_WORKFLOW_ENABLED": "True",
            "AUTO_ASSIGNMENT_WORKER_ENABLED": "True",
            "ACCOUNTABILITY_ENABLED": "True",
        }
    )
    env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(LAUNCHER_SCRIPT), "--once", *args],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )


def test_01_production_db_without_allow_flag_aborts():
    proc = _run_launcher(
        ["--expected-database", "EduSuggest"],
        {"APP_ENV": "production"},
    )
    assert proc.returncode == 3
    assert "worker_db_guard_abort" in (proc.stdout + proc.stderr)
    assert "production_flag_required" in (proc.stdout + proc.stderr)


def test_02_production_flag_with_non_production_app_env_aborts():
    proc = _run_launcher(
        ["--expected-database", "EduSuggest", "--allow-production-database"],
        {"APP_ENV": "development"},
    )
    assert proc.returncode == 3
    assert "production_requires_app_env_production" in (proc.stdout + proc.stderr)


def test_03_wrong_or_wildcard_expected_database_aborts():
    for bad_db in ("EduSuggest*", "EduSuggest_staging", "OtherDB"):
        ok, code, event, _ = authorize_database_target(
            expected_database=bad_db,
            allow_production_database=False,
            app_env="production",
            configured_database="EduSuggest",
            worker_id="prod-worker-01",
        )
        assert not ok and code == 3 and event == "worker_db_guard_abort"


def test_04_current_database_mismatch_aborts():
    base_url = get_settings().database_url.get_secret_value()
    p4_url = base_url.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    eng = create_engine(p4_url, pool_pre_ping=True)
    try:
        ok, event, details = verify_production_database_runtime(
            eng, expected_database="EduSuggest"
        )
        assert not ok
        assert event == "worker_database_guard_failed"
        assert details["actual_database"] == "EduSuggest_phase4_test"
    finally:
        eng.dispose()


def _provision_ephemeral_legacy_db(db_name: str, rev: str):
    base_prefix = get_settings().database_url.get_secret_value().rsplit("/", 1)[0]
    admin_eng = create_engine(f"{base_prefix}/postgres", isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    with admin_eng.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}"'))
        conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    legacy_eng = create_engine(f"{base_prefix}/{db_name}", pool_pre_ping=True)
    with legacy_eng.begin() as conn:
        conn.execute(text('CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)'))
        conn.execute(text("INSERT INTO alembic_version (version_num) VALUES (:r)"), {"r": rev})
        conn.execute(text('CREATE TABLE "DangKyKhoaHoc" ("maDangKy" SERIAL PRIMARY KEY)'))
    return admin_eng, legacy_eng


def test_05_wrong_alembic_revision_aborts():
    db_name = "edusuggest_guard_wrong_rev_test"
    admin_eng, eng = _provision_ephemeral_legacy_db(db_name, "c3d4e5f6a7b8")
    try:
        ok, event, details = verify_production_database_runtime(
            eng,
            expected_database=db_name,
            required_revision=REQUIRED_PRODUCTION_ALEMBIC_REVISION,
        )
        assert not ok
        assert event == "worker_alembic_revision_guard_failed"
        assert details["actual_revision"] != REQUIRED_PRODUCTION_ALEMBIC_REVISION
    finally:
        eng.dispose()
        with admin_eng.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}"'))
        admin_eng.dispose()


def test_06_incomplete_schema_fails_schema_guard():
    db_name = "edusuggest_guard_incomplete_schema_test"
    admin_eng, eng = _provision_ephemeral_legacy_db(db_name, "c3d4e5f6a7b8")
    try:
        with eng.connect() as c:
            p3_rev = c.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        ok, event, _ = verify_production_database_runtime(
            eng,
            expected_database=db_name,
            required_revision=p3_rev,
        )
        assert not ok
        assert event == "worker_schema_guard_failed"
    finally:
        eng.dispose()
        with admin_eng.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}"'))
        admin_eng.dispose()


def test_07_workflow_flag_off_aborts():
    proc = _run_launcher(
        ["--expected-database", "EduSuggest_phase4_test"],
        {"AUTO_ASSIGNMENT_WORKFLOW_ENABLED": "False"},
    )
    assert proc.returncode == 2
    assert "AUTO_ASSIGNMENT_WORKFLOW_ENABLED" in (proc.stdout + proc.stderr)


def test_08_worker_flag_off_aborts():
    proc = _run_launcher(
        ["--expected-database", "EduSuggest_phase4_test"],
        {"AUTO_ASSIGNMENT_WORKER_ENABLED": "False"},
    )
    assert proc.returncode == 2
    assert "AUTO_ASSIGNMENT_WORKER_ENABLED" in (proc.stdout + proc.stderr)


def test_09_unlisted_database_aborts():
    proc = _run_launcher(
        ["--expected-database", "edusuggest_phase64_staging"],
        {"APP_ENV": "development"},
    )
    assert proc.returncode == 3
    assert "worker_db_guard_abort" in (proc.stdout + proc.stderr)


def test_10_production_flag_used_on_test_database_aborts():
    proc = _run_launcher(
        ["--expected-database", "EduSuggest_phase4_test", "--allow-production-database"],
        {"APP_ENV": "production"},
    )
    assert proc.returncode == 3
    assert "production_flag_disallowed_for_non_production_db" in (proc.stdout + proc.stderr)


def test_11_valid_production_configuration_authorized_and_runtime_verified():
    ok, code, event, details = authorize_database_target(
        expected_database=PRODUCTION_DATABASE_NAME,
        allow_production_database=True,
        app_env="production",
        configured_database=PRODUCTION_DATABASE_NAME,
        worker_id="prod-assignment-worker-01",
    )
    assert ok and code == 0 and event == "authorized_production" and details["mode"] == "production"

    # Runtime verification on isolated 35-table e5f6a7b8c9d0 DB (EduSuggest_phase4_test, READ ONLY)
    base_url = get_settings().database_url.get_secret_value()
    p4_url = base_url.rsplit("/", 1)[0] + "/EduSuggest_phase4_test"
    eng = create_engine(p4_url, pool_pre_ping=True)
    try:
        ok_rt, rt_ev, rt_det = verify_production_database_runtime(
            eng,
            expected_database="EduSuggest_phase4_test",
            required_revision=REQUIRED_PRODUCTION_ALEMBIC_REVISION,
        )
        assert ok_rt and rt_ev == "runtime_verified" and rt_det["revision"] == REQUIRED_PRODUCTION_ALEMBIC_REVISION
    finally:
        eng.dispose()


def test_12_accountability_off_does_not_block_or_weaken_safety_guard():
    # Accountability OFF still aborts on unauthorized Production DB
    proc_abort = _run_launcher(
        ["--expected-database", "EduSuggest"],
        {"APP_ENV": "production", "ACCOUNTABILITY_ENABLED": "False"},
    )
    assert proc_abort.returncode == 3
    assert "worker_db_guard_abort" in (proc_abort.stdout + proc_abort.stderr)

    # Accountability OFF is allowed to run one tick on authorized test DB
    proc_ok = _run_launcher(
        ["--expected-database", "EduSuggest_phase4_test", "--worker-id", "p64d-acc-off-test"],
        {"APP_ENV": "development", "ACCOUNTABILITY_ENABLED": "False"},
    )
    assert proc_ok.returncode == 0
    assert '"accountability_enabled": false' in (proc_ok.stdout + proc_ok.stderr)


def test_13_invalid_worker_identity_rejected_without_side_effects():
    ok, code, event, _ = authorize_database_target(
        expected_database=PRODUCTION_DATABASE_NAME,
        allow_production_database=True,
        app_env="production",
        configured_database=PRODUCTION_DATABASE_NAME,
        worker_id="bad worker/id;drop",
    )
    assert not ok and code == 2 and event == "worker_invalid_identity"


def test_14_configured_db_mismatch_blocks_production_launch():
    ok, code, event, details = authorize_database_target(
        expected_database=PRODUCTION_DATABASE_NAME,
        allow_production_database=True,
        app_env="production",
        configured_database="EduSuggest_phase4_test",
        worker_id="prod-assignment-worker-01",
    )
    assert not ok and code == 3 and event == "worker_db_guard_abort"
    assert details["reason"] == "configured_database_must_match_production"
