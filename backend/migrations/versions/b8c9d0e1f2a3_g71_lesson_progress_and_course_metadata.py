"""GĐ7.1 Migration M1: Per-lesson progress, video metadata & course academic fields.

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-12-03 09:45:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. BaiHoc: content type, actual video duration (seconds), quiz requirement flag
    op.add_column(
        "BaiHoc",
        sa.Column("loaiNoiDung", sa.String(length=30), nullable=False, server_default="TEXT"),
    )
    op.add_column(
        "BaiHoc",
        sa.Column("thoiLuongVideoGiay", sa.Integer(), nullable=True),
    )
    op.add_column(
        "BaiHoc",
        sa.Column("yeuCauKiemTra", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_check_constraint(
        "ck_BaiHoc_loaiNoiDung",
        "BaiHoc",
        '"loaiNoiDung" IN (\'TEXT\', \'VIDEO\', \'MIXED\')',
    )
    op.create_check_constraint(
        "ck_BaiHoc_thoiLuongVideoGiay_pos",
        "BaiHoc",
        '"thoiLuongVideoGiay" IS NULL OR "thoiLuongVideoGiay" > 0',
    )

    # 2. LichSuHocTap: real playback position, furthest reached position, canonical completion state
    #    Legacy columns `tienDo` and `thoiGianXem` are preserved untouched in M1.
    op.add_column(
        "LichSuHocTap",
        sa.Column("viTriXemCuoiGiay", sa.Integer(), nullable=True),
    )
    op.add_column(
        "LichSuHocTap",
        sa.Column("viTriXaNhatGiay", sa.Integer(), nullable=True),
    )
    op.add_column(
        "LichSuHocTap",
        sa.Column("daHoanThanh", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column(
        "LichSuHocTap",
        sa.Column("thoiDiemHoanThanh", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "LichSuHocTap",
        sa.Column("ngayCapNhat", sa.DateTime(), nullable=True),
    )
    op.create_check_constraint(
        "ck_LichSuHocTap_viTriXemCuoi_nonneg",
        "LichSuHocTap",
        '"viTriXemCuoiGiay" IS NULL OR "viTriXemCuoiGiay" >= 0',
    )
    op.create_check_constraint(
        "ck_LichSuHocTap_viTriXaNhat_nonneg",
        "LichSuHocTap",
        '"viTriXaNhatGiay" IS NULL OR "viTriXaNhatGiay" >= 0',
    )
    op.create_unique_constraint(
        "uq_LichSuHocTap_user_course_lesson",
        "LichSuHocTap",
        ["maNguoiDung", "maKhoaHoc", "maBaiHoc"],
    )

    # 3. KhoaHoc: structured academic metadata fields
    op.add_column("KhoaHoc", sa.Column("mucTieu", sa.Text(), nullable=True))
    op.add_column("KhoaHoc", sa.Column("doiTuong", sa.Text(), nullable=True))
    op.add_column("KhoaHoc", sa.Column("kienThucTienQuyet", sa.Text(), nullable=True))
    op.add_column("KhoaHoc", sa.Column("ketQuaDatDuoc", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("KhoaHoc", "ketQuaDatDuoc")
    op.drop_column("KhoaHoc", "kienThucTienQuyet")
    op.drop_column("KhoaHoc", "doiTuong")
    op.drop_column("KhoaHoc", "mucTieu")

    op.drop_constraint("uq_LichSuHocTap_user_course_lesson", "LichSuHocTap", type_="unique")
    op.drop_constraint("ck_LichSuHocTap_viTriXaNhat_nonneg", "LichSuHocTap", type_="check")
    op.drop_constraint("ck_LichSuHocTap_viTriXemCuoi_nonneg", "LichSuHocTap", type_="check")
    op.drop_column("LichSuHocTap", "ngayCapNhat")
    op.drop_column("LichSuHocTap", "thoiDiemHoanThanh")
    op.drop_column("LichSuHocTap", "daHoanThanh")
    op.drop_column("LichSuHocTap", "viTriXaNhatGiay")
    op.drop_column("LichSuHocTap", "viTriXemCuoiGiay")

    op.drop_constraint("ck_BaiHoc_thoiLuongVideoGiay_pos", "BaiHoc", type_="check")
    op.drop_constraint("ck_BaiHoc_loaiNoiDung", "BaiHoc", type_="check")
    op.drop_column("BaiHoc", "yeuCauKiemTra")
    op.drop_column("BaiHoc", "thoiLuongVideoGiay")
    op.drop_column("BaiHoc", "loaiNoiDung")
