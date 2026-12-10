"""g72_quiz_assessment_system

Revision ID: c9d0e1f2a3b4
Revises: b8c9d0e1f2a3
Create Date: 2026-12-03 12:35:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c9d0e1f2a3b4"
down_revision = "b8c9d0e1f2a3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "BaiKiemTra",
        sa.Column("maBaiKiemTra", sa.Integer(), primary_key=True),
        sa.Column("maBaiHoc", sa.Integer(), sa.ForeignKey("BaiHoc.maBaiHoc", ondelete="CASCADE"), nullable=False),
        sa.Column("phienBan", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("tieuDe", sa.String(length=255), nullable=False),
        sa.Column("moTa", sa.Text(), nullable=True),
        sa.Column("diemDatPhanTram", sa.Numeric(5, 2), nullable=False, server_default=sa.text("80.00")),
        sa.Column("soLanLamToiDa", sa.Integer(), nullable=True),
        sa.Column("trangThai", sa.String(length=30), nullable=False, server_default=sa.text("'DRAFT'")),
        sa.Column("ngayTao", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("ngayCapNhat", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("maBaiHoc", "phienBan", name="uq_BaiKiemTra_lesson_version"),
        sa.CheckConstraint('"diemDatPhanTram" > 0 AND "diemDatPhanTram" <= 100', name="ck_BaiKiemTra_diemDat_range"),
        sa.CheckConstraint('"phienBan" >= 1', name="ck_BaiKiemTra_phienBan_positive"),
        sa.CheckConstraint(
            '"trangThai" IN (\'DRAFT\', \'APPROVED_ACTIVE\', \'ARCHIVED\')',
            name="ck_BaiKiemTra_trangThai",
        ),
    )
    op.create_index("ix_BaiKiemTra_maBaiHoc", "BaiKiemTra", ["maBaiHoc"])

    op.create_table(
        "CauHoiKiemTra",
        sa.Column("maCauHoi", sa.Integer(), primary_key=True),
        sa.Column("maBaiKiemTra", sa.Integer(), sa.ForeignKey("BaiKiemTra.maBaiKiemTra", ondelete="CASCADE"), nullable=False),
        sa.Column("thuTu", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("noiDungCauHoi", sa.Text(), nullable=False),
        sa.Column("loaiCauHoi", sa.String(length=20), nullable=False, server_default=sa.text("'SINGLE_CHOICE'")),
        sa.Column("giaiThich", sa.Text(), nullable=True),
        sa.CheckConstraint('"loaiCauHoi" IN (\'SINGLE_CHOICE\', \'MULTI_CHOICE\')', name="ck_CauHoiKiemTra_loai"),
    )
    op.create_index("ix_CauHoiKiemTra_maBaiKiemTra", "CauHoiKiemTra", ["maBaiKiemTra"])

    op.create_table(
        "LuaChonCauHoi",
        sa.Column("maLuaChon", sa.Integer(), primary_key=True),
        sa.Column("maCauHoi", sa.Integer(), sa.ForeignKey("CauHoiKiemTra.maCauHoi", ondelete="CASCADE"), nullable=False),
        sa.Column("thuTu", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("noiDung", sa.Text(), nullable=False),
        sa.Column("laDapAnDung", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index("ix_LuaChonCauHoi_maCauHoi", "LuaChonCauHoi", ["maCauHoi"])

    op.create_table(
        "LanLamBaiKiemTra",
        sa.Column("maLanLam", sa.Integer(), primary_key=True),
        sa.Column("maBaiKiemTra", sa.Integer(), sa.ForeignKey("BaiKiemTra.maBaiKiemTra", ondelete="RESTRICT"), nullable=False),
        sa.Column("maNguoiDung", sa.Integer(), sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="CASCADE"), nullable=False),
        sa.Column("tongCauHoi", sa.Integer(), nullable=False),
        sa.Column("soCauDung", sa.Integer(), nullable=False),
        sa.Column("diemPhanTram", sa.Numeric(5, 2), nullable=False),
        sa.Column("datYeuCau", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("thoiDiemBatDau", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("thoiDiemNop", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint('"diemPhanTram" >= 0 AND "diemPhanTram" <= 100', name="ck_LanLamBaiKiemTra_diem_range"),
    )
    op.create_index("ix_LanLamBaiKiemTra_user_quiz", "LanLamBaiKiemTra", ["maNguoiDung", "maBaiKiemTra"])

    op.create_table(
        "ChiTietTraLoiKiemTra",
        sa.Column("maChiTiet", sa.Integer(), primary_key=True),
        sa.Column("maLanLam", sa.Integer(), sa.ForeignKey("LanLamBaiKiemTra.maLanLam", ondelete="CASCADE"), nullable=False),
        sa.Column("maCauHoi", sa.Integer(), sa.ForeignKey("CauHoiKiemTra.maCauHoi", ondelete="RESTRICT"), nullable=False),
        sa.Column("danhSachMaLuaChon", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("dungHaySai", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index("ix_ChiTietTraLoiKiemTra_maLanLam", "ChiTietTraLoiKiemTra", ["maLanLam"])


def downgrade() -> None:
    op.drop_index("ix_ChiTietTraLoiKiemTra_maLanLam", table_name="ChiTietTraLoiKiemTra")
    op.drop_table("ChiTietTraLoiKiemTra")
    op.drop_index("ix_LanLamBaiKiemTra_user_quiz", table_name="LanLamBaiKiemTra")
    op.drop_table("LanLamBaiKiemTra")
    op.drop_index("ix_LuaChonCauHoi_maCauHoi", table_name="LuaChonCauHoi")
    op.drop_table("LuaChonCauHoi")
    op.drop_index("ix_CauHoiKiemTra_maBaiKiemTra", table_name="CauHoiKiemTra")
    op.drop_table("CauHoiKiemTra")
    op.drop_index("ix_BaiKiemTra_maBaiHoc", table_name="BaiKiemTra")
    op.drop_table("BaiKiemTra")
