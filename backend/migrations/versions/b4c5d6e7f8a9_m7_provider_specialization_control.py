"""M7: Provider Specialization Control (DonXinNhaCungCapDanhMuc + NhaCungCapDanhMuc).

Option A strictly applied: NO automatic backfill of provider category permissions.

Revision ID: b4c5d6e7f8a9
Revises: a3b4c5d6e7f8
Create Date: 2026-12-15
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "b4c5d6e7f8a9"
down_revision = "a3b4c5d6e7f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Extend DonXinNhaCungCap with loaiDon, linkMinhChung, maNguoiXuLy
    op.add_column(
        "DonXinNhaCungCap",
        sa.Column(
            "loaiDon",
            sa.String(length=24),
            nullable=False,
            server_default="INITIAL",
        ),
    )
    op.add_column(
        "DonXinNhaCungCap",
        sa.Column("linkMinhChung", sa.Text(), nullable=True),
    )
    op.add_column(
        "DonXinNhaCungCap",
        sa.Column(
            "maNguoiXuLy",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_check_constraint(
        "ck_DonXinNhaCungCap_loaiDon",
        "DonXinNhaCungCap",
        "\"loaiDon\" IN ('INITIAL', 'ADD_SPECIALTY')",
    )
    op.create_index(
        "ix_DonXinNhaCungCap_loaiDon",
        "DonXinNhaCungCap",
        ["loaiDon"],
    )

    # 2. DonXinNhaCungCapDanhMuc — per-category items inside each application
    op.create_table(
        "DonXinNhaCungCapDanhMuc",
        sa.Column("maChiTiet", sa.Integer(), primary_key=True),
        sa.Column(
            "maDon",
            sa.Integer(),
            sa.ForeignKey("DonXinNhaCungCap.maDon", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "maDanhMuc",
            sa.Integer(),
            sa.ForeignKey("DanhMuc.maDanhMuc", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "trangThai",
            sa.String(length=24),
            nullable=False,
            server_default="PENDING",
        ),
        sa.Column("lyDoTuChoi", sa.Text(), nullable=True),
        sa.Column(
            "maNguoiXuLy",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ngayXuLy", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "\"trangThai\" IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_DonXinNhaCungCapDanhMuc_trangThai",
        ),
        sa.UniqueConstraint(
            "maDon",
            "maDanhMuc",
            name="uq_DonXinNhaCungCapDanhMuc_don_dm",
        ),
    )
    op.create_index(
        "ix_DonXinNhaCungCapDanhMuc_maDon",
        "DonXinNhaCungCapDanhMuc",
        ["maDon"],
    )
    op.create_index(
        "ix_DonXinNhaCungCapDanhMuc_dm_status",
        "DonXinNhaCungCapDanhMuc",
        ["maDanhMuc", "trangThai"],
    )

    # 3. NhaCungCapDanhMuc — authoritative per-provider category authorization table
    op.create_table(
        "NhaCungCapDanhMuc",
        sa.Column("maQuyenDanhMuc", sa.Integer(), primary_key=True),
        sa.Column(
            "maNhaCungCap",
            sa.Integer(),
            sa.ForeignKey("NhaCungCapKhoaHoc.maNhaCungCap", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "maDanhMuc",
            sa.Integer(),
            sa.ForeignKey("DanhMuc.maDanhMuc", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "trangThai",
            sa.String(length=24),
            nullable=False,
            server_default="ACTIVE",
        ),
        sa.Column(
            "maDonNguon",
            sa.Integer(),
            sa.ForeignKey("DonXinNhaCungCap.maDon", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "maNguoiCapQuyen",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "ngayCapQuyen",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "maNguoiThuHoi",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ngayThuHoi", sa.DateTime(), nullable=True),
        sa.Column("lyDoThuHoi", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "\"trangThai\" IN ('ACTIVE', 'REVOKED')",
            name="ck_NhaCungCapDanhMuc_trangThai",
        ),
        sa.UniqueConstraint(
            "maNhaCungCap",
            "maDanhMuc",
            name="uq_NhaCungCapDanhMuc_ncc_dm",
        ),
    )
    op.create_index(
        "ix_NhaCungCapDanhMuc_ncc_status",
        "NhaCungCapDanhMuc",
        ["maNhaCungCap", "trangThai"],
    )
    op.create_index(
        "ix_NhaCungCapDanhMuc_maDanhMuc",
        "NhaCungCapDanhMuc",
        ["maDanhMuc"],
    )


def downgrade() -> None:
    op.drop_index("ix_NhaCungCapDanhMuc_maDanhMuc", table_name="NhaCungCapDanhMuc")
    op.drop_index("ix_NhaCungCapDanhMuc_ncc_status", table_name="NhaCungCapDanhMuc")
    op.drop_table("NhaCungCapDanhMuc")

    op.drop_index("ix_DonXinNhaCungCapDanhMuc_dm_status", table_name="DonXinNhaCungCapDanhMuc")
    op.drop_index("ix_DonXinNhaCungCapDanhMuc_maDon", table_name="DonXinNhaCungCapDanhMuc")
    op.drop_table("DonXinNhaCungCapDanhMuc")

    op.drop_index("ix_DonXinNhaCungCap_loaiDon", table_name="DonXinNhaCungCap")
    op.drop_constraint("ck_DonXinNhaCungCap_loaiDon", "DonXinNhaCungCap", type_="check")
    op.drop_column("DonXinNhaCungCap", "maNguoiXuLy")
    op.drop_column("DonXinNhaCungCap", "linkMinhChung")
    op.drop_column("DonXinNhaCungCap", "loaiDon")
