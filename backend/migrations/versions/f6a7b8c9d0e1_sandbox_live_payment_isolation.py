"""GĐ6.5F: Sandbox/Live Payment Environment Isolation (e5f6a7b8c9d0 -> f6a7b8c9d0e1).

Additive, zero-downtime migration preserving all 35 tables, 150 LEGACY ACTIVE
enrollments, 300 learning history records, and Official Dataset V2:
- Adds `moiTruongThanhToan` (MOCK | SANDBOX | LIVE) to DonHang, ThanhToan,
  HoanTienNgoaiLe (NOT NULL) and DangKyKhoaHoc (NULL allowed for LEGACY/FREE).
- Extends `ck_ThanhToan_congThanhToan` to ('MOCK_SANDBOX', 'VNPAY_SANDBOX', 'VNPAY_LIVE')
  and enforces DB-level gateway <-> environment consistency (`ck_ThanhToan_gateway_env_consistent`).
- Extends `ck_DangKyKhoaHoc_nguonCapQuyen` to ('LEGACY', 'FREE', 'PURCHASE', 'SANDBOX_PURCHASE')
  and enforces source <-> environment consistency (`ck_DangKyKhoaHoc_source_env_consistent`).
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "f6a7b8c9d0e1"
down_revision = "e5f6a7b8c9d0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. DonHang.moiTruongThanhToan
    op.add_column(
        "DonHang",
        sa.Column(
            "moiTruongThanhToan",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'SANDBOX'"),
        ),
    )

    # 2. ThanhToan.moiTruongThanhToan + extended gateway constraint
    op.add_column(
        "ThanhToan",
        sa.Column(
            "moiTruongThanhToan",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'SANDBOX'"),
        ),
    )
    # Deterministic backfill of ThanhToan from congThanhToan evidence
    op.execute(
        """
        UPDATE "ThanhToan"
        SET "moiTruongThanhToan" = CASE
            WHEN "congThanhToan" = 'MOCK_SANDBOX' THEN 'MOCK'
            WHEN "congThanhToan" = 'VNPAY_SANDBOX' THEN 'SANDBOX'
            WHEN "congThanhToan" = 'VNPAY_LIVE' THEN 'LIVE'
            ELSE 'SANDBOX'
        END
        """
    )
    # Backfill DonHang from linked ThanhToan evidence (latest payment per order)
    op.execute(
        """
        UPDATE "DonHang" d
        SET "moiTruongThanhToan" = sub."moiTruongThanhToan"
        FROM (
            SELECT DISTINCT ON ("maDonHang") "maDonHang", "moiTruongThanhToan"
            FROM "ThanhToan"
            ORDER BY "maDonHang", "maThanhToan" DESC
        ) sub
        WHERE d."maDonHang" = sub."maDonHang"
        """
    )

    op.drop_constraint("ck_ThanhToan_congThanhToan", "ThanhToan", type_="check")
    op.create_check_constraint(
        "ck_ThanhToan_congThanhToan",
        "ThanhToan",
        "\"congThanhToan\" IN ('MOCK_SANDBOX', 'VNPAY_SANDBOX', 'VNPAY_LIVE')",
    )
    op.create_check_constraint(
        "ck_ThanhToan_moiTruongThanhToan",
        "ThanhToan",
        "\"moiTruongThanhToan\" IN ('MOCK', 'SANDBOX', 'LIVE')",
    )
    op.create_check_constraint(
        "ck_ThanhToan_gateway_env_consistent",
        "ThanhToan",
        "("
        "(\"congThanhToan\" = 'MOCK_SANDBOX' AND \"moiTruongThanhToan\" = 'MOCK') OR "
        "(\"congThanhToan\" = 'VNPAY_SANDBOX' AND \"moiTruongThanhToan\" = 'SANDBOX') OR "
        "(\"congThanhToan\" = 'VNPAY_LIVE' AND \"moiTruongThanhToan\" = 'LIVE')"
        ")",
    )
    op.create_check_constraint(
        "ck_DonHang_moiTruongThanhToan",
        "DonHang",
        "\"moiTruongThanhToan\" IN ('MOCK', 'SANDBOX', 'LIVE')",
    )
    op.create_index(
        "ix_DonHang_env_status",
        "DonHang",
        ["moiTruongThanhToan", "trangThai"],
    )

    # 3. HoanTienNgoaiLe.moiTruongThanhToan
    op.add_column(
        "HoanTienNgoaiLe",
        sa.Column(
            "moiTruongThanhToan",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'SANDBOX'"),
        ),
    )
    op.execute(
        """
        UPDATE "HoanTienNgoaiLe" h
        SET "moiTruongThanhToan" = t."moiTruongThanhToan"
        FROM "ThanhToan" t
        WHERE h."maThanhToan" = t."maThanhToan"
        """
    )
    op.create_check_constraint(
        "ck_HoanTienNgoaiLe_moiTruongThanhToan",
        "HoanTienNgoaiLe",
        "\"moiTruongThanhToan\" IN ('MOCK', 'SANDBOX', 'LIVE')",
    )

    # 4. DangKyKhoaHoc.moiTruongThanhToan + SANDBOX_PURCHASE grant source
    op.add_column(
        "DangKyKhoaHoc",
        sa.Column(
            "moiTruongThanhToan",
            sa.String(length=20),
            nullable=True,
        ),
    )
    op.drop_constraint("ck_DangKyKhoaHoc_nguonCapQuyen", "DangKyKhoaHoc", type_="check")
    op.create_check_constraint(
        "ck_DangKyKhoaHoc_nguonCapQuyen",
        "DangKyKhoaHoc",
        "\"nguonCapQuyen\" IN ('LEGACY', 'FREE', 'PURCHASE', 'SANDBOX_PURCHASE')",
    )
    # Backfill DangKyKhoaHoc ONLY from linked DonHang evidence (never guess; LEGACY/FREE remain NULL)
    op.execute(
        """
        UPDATE "DangKyKhoaHoc" dk
        SET "moiTruongThanhToan" = d."moiTruongThanhToan",
            "nguonCapQuyen" = CASE
                WHEN dk."nguonCapQuyen" = 'PURCHASE' AND d."moiTruongThanhToan" IN ('MOCK', 'SANDBOX')
                    THEN 'SANDBOX_PURCHASE'
                ELSE dk."nguonCapQuyen"
            END
        FROM "DonHang" d
        WHERE dk."maDonHang" = d."maDonHang"
          AND dk."nguonCapQuyen" IN ('PURCHASE', 'SANDBOX_PURCHASE')
        """
    )
    op.create_check_constraint(
        "ck_DangKyKhoaHoc_moiTruongThanhToan",
        "DangKyKhoaHoc",
        "\"moiTruongThanhToan\" IS NULL OR \"moiTruongThanhToan\" IN ('MOCK', 'SANDBOX', 'LIVE')",
    )
    op.create_check_constraint(
        "ck_DangKyKhoaHoc_source_env_consistent",
        "DangKyKhoaHoc",
        "("
        "(\"nguonCapQuyen\" IN ('LEGACY', 'FREE') AND \"moiTruongThanhToan\" IS NULL) OR "
        "(\"nguonCapQuyen\" = 'SANDBOX_PURCHASE' AND \"moiTruongThanhToan\" IN ('MOCK', 'SANDBOX')) OR "
        "(\"nguonCapQuyen\" = 'PURCHASE' AND (\"moiTruongThanhToan\" IS NULL OR \"moiTruongThanhToan\" IN ('MOCK', 'SANDBOX', 'LIVE')))"
        ")",
    )


def downgrade() -> None:
    # Safe downgrade ONLY when no VNPAY_LIVE rows exist; maps SANDBOX_PURCHASE back to PURCHASE
    op.drop_constraint("ck_DangKyKhoaHoc_source_env_consistent", "DangKyKhoaHoc", type_="check")
    op.drop_constraint("ck_DangKyKhoaHoc_moiTruongThanhToan", "DangKyKhoaHoc", type_="check")
    op.execute(
        """
        UPDATE "DangKyKhoaHoc"
        SET "nguonCapQuyen" = 'PURCHASE'
        WHERE "nguonCapQuyen" = 'SANDBOX_PURCHASE'
        """
    )
    op.drop_constraint("ck_DangKyKhoaHoc_nguonCapQuyen", "DangKyKhoaHoc", type_="check")
    op.create_check_constraint(
        "ck_DangKyKhoaHoc_nguonCapQuyen",
        "DangKyKhoaHoc",
        "\"nguonCapQuyen\" IN ('LEGACY', 'FREE', 'PURCHASE')",
    )
    op.drop_column("DangKyKhoaHoc", "moiTruongThanhToan")

    op.drop_constraint("ck_HoanTienNgoaiLe_moiTruongThanhToan", "HoanTienNgoaiLe", type_="check")
    op.drop_column("HoanTienNgoaiLe", "moiTruongThanhToan")

    op.drop_index("ix_DonHang_env_status", table_name="DonHang")
    op.drop_constraint("ck_DonHang_moiTruongThanhToan", "DonHang", type_="check")
    op.drop_constraint("ck_ThanhToan_gateway_env_consistent", "ThanhToan", type_="check")
    op.drop_constraint("ck_ThanhToan_moiTruongThanhToan", "ThanhToan", type_="check")
    op.drop_constraint("ck_ThanhToan_congThanhToan", "ThanhToan", type_="check")
    op.create_check_constraint(
        "ck_ThanhToan_congThanhToan",
        "ThanhToan",
        "\"congThanhToan\" IN ('MOCK_SANDBOX', 'VNPAY_SANDBOX')",
    )
    op.drop_column("ThanhToan", "moiTruongThanhToan")
    op.drop_column("DonHang", "moiTruongThanhToan")
