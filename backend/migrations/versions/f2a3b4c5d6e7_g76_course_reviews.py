"""g76_course_reviews

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-12-10 22:20:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "f2a3b4c5d6e7"
down_revision = "e1f2a3b4c5d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "DanhGiaKhoaHoc",
        sa.Column("maDanhGia", sa.Integer(), primary_key=True),
        sa.Column(
            "maNguoiDung",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maKhoaHoc",
            sa.Integer(),
            sa.ForeignKey("KhoaHoc.maKhoaHoc", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("soSao", sa.Integer(), nullable=False),
        sa.Column("noiDung", sa.Text(), nullable=True),
        sa.Column(
            "trangThai",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'VISIBLE'"),
        ),
        sa.Column("phanHoiNhaPhatTrien", sa.Text(), nullable=True),
        sa.Column(
            "maNguoiPhanHoi",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ngayPhanHoi", sa.DateTime(), nullable=True),
        sa.Column("lyDoAn", sa.Text(), nullable=True),
        sa.Column(
            "maNguoiXuLy",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ngayXuLy", sa.DateTime(), nullable=True),
        sa.Column(
            "ngayTao",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')"),
        ),
        sa.Column(
            "ngayCapNhat",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')"),
        ),
        sa.UniqueConstraint("maNguoiDung", "maKhoaHoc", name="uq_DanhGiaKhoaHoc_user_course"),
        sa.CheckConstraint(
            '"soSao" >= 1 AND "soSao" <= 5',
            name="ck_DanhGiaKhoaHoc_soSao_range",
        ),
        sa.CheckConstraint(
            "\"trangThai\" IN ('VISIBLE', 'REMOVED', 'HIDDEN')",
            name="ck_DanhGiaKhoaHoc_trangThai",
        ),
    )
    op.create_index(
        "ix_DanhGiaKhoaHoc_course_status_created",
        "DanhGiaKhoaHoc",
        ["maKhoaHoc", "trangThai", "ngayTao"],
    )
    op.create_index(
        "ix_DanhGiaKhoaHoc_status_created",
        "DanhGiaKhoaHoc",
        ["trangThai", "ngayTao"],
    )
    op.create_index(
        "ix_DanhGiaKhoaHoc_user",
        "DanhGiaKhoaHoc",
        ["maNguoiDung"],
    )


def downgrade() -> None:
    op.drop_index("ix_DanhGiaKhoaHoc_user", table_name="DanhGiaKhoaHoc")
    op.drop_index("ix_DanhGiaKhoaHoc_status_created", table_name="DanhGiaKhoaHoc")
    op.drop_index("ix_DanhGiaKhoaHoc_course_status_created", table_name="DanhGiaKhoaHoc")
    op.drop_table("DanhGiaKhoaHoc")
