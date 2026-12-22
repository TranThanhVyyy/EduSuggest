"""M6: Add TaiKhoanLienKet for Google Identity Services OAuth/OIDC linking.

Revision ID: a3b4c5d6e7f8
Revises: f2a3b4c5d6e7
Create Date: 2026-12-10
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "a3b4c5d6e7f8"
down_revision = "f2a3b4c5d6e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "TaiKhoanLienKet",
        sa.Column("maLienKet", sa.Integer(), primary_key=True),
        sa.Column(
            "maNguoiDung",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("nhaCungCapXacThuc", sa.String(length=32), nullable=False),
        sa.Column("dinhDanhBenNgoai", sa.String(length=255), nullable=False),
        sa.Column("emailLienKet", sa.String(length=255), nullable=False),
        sa.Column(
            "ngayLienKet",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.CheckConstraint(
            '"nhaCungCapXacThuc" IN (\'GOOGLE\')',
            name="ck_TaiKhoanLienKet_nhaCungCap",
        ),
        sa.UniqueConstraint(
            "nhaCungCapXacThuc",
            "dinhDanhBenNgoai",
            name="uq_TaiKhoanLienKet_provider_sub",
        ),
        sa.UniqueConstraint(
            "maNguoiDung",
            "nhaCungCapXacThuc",
            name="uq_TaiKhoanLienKet_user_provider",
        ),
    )
    op.create_index(
        "ix_TaiKhoanLienKet_maNguoiDung",
        "TaiKhoanLienKet",
        ["maNguoiDung"],
    )
    op.create_index(
        "ix_TaiKhoanLienKet_emailLienKet",
        "TaiKhoanLienKet",
        ["emailLienKet"],
    )


def downgrade() -> None:
    op.drop_index("ix_TaiKhoanLienKet_emailLienKet", table_name="TaiKhoanLienKet")
    op.drop_index("ix_TaiKhoanLienKet_maNguoiDung", table_name="TaiKhoanLienKet")
    op.drop_table("TaiKhoanLienKet")
