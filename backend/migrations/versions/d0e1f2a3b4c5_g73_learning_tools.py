"""g73_learning_tools

Revision ID: d0e1f2a3b4c5
Revises: c9d0e1f2a3b4
Create Date: 2026-12-03 16:10:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "d0e1f2a3b4c5"
down_revision = "c9d0e1f2a3b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "CongCuHocTap",
        sa.Column("maCongCu", sa.Integer(), primary_key=True),
        sa.Column("tenCongCu", sa.String(length=160), nullable=False),
        sa.Column("moTa", sa.Text(), nullable=True),
        sa.Column("trangChuChinhThuc", sa.String(length=500), nullable=True),
        sa.Column("duongDanTaiXuong", sa.String(length=500), nullable=True),
        sa.Column("huongDanCaiDatChung", sa.Text(), nullable=True),
        sa.Column("trangThai", sa.String(length=20), nullable=False, server_default=sa.text("'ACTIVE'")),
        sa.Column("ngayTao", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("ngayCapNhat", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("tenCongCu", name="uq_CongCuHocTap_tenCongCu"),
        sa.CheckConstraint(
            '"trangThai" IN (\'ACTIVE\', \'INACTIVE\')',
            name="ck_CongCuHocTap_trangThai",
        ),
    )
    op.create_index("ix_CongCuHocTap_trangThai", "CongCuHocTap", ["trangThai"])

    op.create_table(
        "LienKetCongCuHocTap",
        sa.Column("maLienKet", sa.Integer(), primary_key=True),
        sa.Column(
            "maCongCu",
            sa.Integer(),
            sa.ForeignKey("CongCuHocTap.maCongCu", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maKhoaHoc",
            sa.Integer(),
            sa.ForeignKey("KhoaHoc.maKhoaHoc", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "maBaiHoc",
            sa.Integer(),
            sa.ForeignKey("BaiHoc.maBaiHoc", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("phienBanYeuCau", sa.String(length=100), nullable=True),
        sa.Column("mucDichSuDung", sa.Text(), nullable=True),
        sa.Column("mucDoYeuCau", sa.String(length=20), nullable=False, server_default=sa.text("'REQUIRED'")),
        sa.Column("huongDanRieng", sa.Text(), nullable=True),
        sa.Column("lenhCaiDat", sa.Text(), nullable=True),
        sa.Column("thuTu", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("ngayTao", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("ngayCapNhat", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            '("maKhoaHoc" IS NOT NULL AND "maBaiHoc" IS NULL) OR ("maKhoaHoc" IS NULL AND "maBaiHoc" IS NOT NULL)',
            name="ck_LienKetCongCu_exactly_one_target",
        ),
        sa.CheckConstraint(
            '"mucDoYeuCau" IN (\'REQUIRED\', \'RECOMMENDED\')',
            name="ck_LienKetCongCu_mucDoYeuCau",
        ),
        sa.CheckConstraint('"thuTu" >= 1', name="ck_LienKetCongCu_thuTu_positive"),
    )
    op.create_index("ix_LienKetCongCu_maCongCu", "LienKetCongCuHocTap", ["maCongCu"])
    op.create_index("ix_LienKetCongCu_maKhoaHoc", "LienKetCongCuHocTap", ["maKhoaHoc"])
    op.create_index("ix_LienKetCongCu_maBaiHoc", "LienKetCongCuHocTap", ["maBaiHoc"])
    op.create_index(
        "uq_LienKetCongCu_course_tool",
        "LienKetCongCuHocTap",
        ["maKhoaHoc", "maCongCu"],
        unique=True,
        postgresql_where=sa.text('"maKhoaHoc" IS NOT NULL'),
    )
    op.create_index(
        "uq_LienKetCongCu_lesson_tool",
        "LienKetCongCuHocTap",
        ["maBaiHoc", "maCongCu"],
        unique=True,
        postgresql_where=sa.text('"maBaiHoc" IS NOT NULL'),
    )


def downgrade() -> None:
    op.drop_index("uq_LienKetCongCu_lesson_tool", table_name="LienKetCongCuHocTap")
    op.drop_index("uq_LienKetCongCu_course_tool", table_name="LienKetCongCuHocTap")
    op.drop_index("ix_LienKetCongCu_maBaiHoc", table_name="LienKetCongCuHocTap")
    op.drop_index("ix_LienKetCongCu_maKhoaHoc", table_name="LienKetCongCuHocTap")
    op.drop_index("ix_LienKetCongCu_maCongCu", table_name="LienKetCongCuHocTap")
    op.drop_table("LienKetCongCuHocTap")
    op.drop_index("ix_CongCuHocTap_trangThai", table_name="CongCuHocTap")
    op.drop_table("CongCuHocTap")
