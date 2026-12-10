"""g75b_revenue_sharing

Revision ID: e1f2a3b4c5d6
Revises: d0e1f2a3b4c5
Create Date: 2026-12-10 21:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "e1f2a3b4c5d6"
down_revision = "d0e1f2a3b4c5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ChinhSachHoaHong",
        sa.Column("maChinhSach", sa.Integer(), primary_key=True),
        sa.Column("phienBan", sa.Integer(), nullable=False),
        sa.Column("tyLeNhaPhatTrien", sa.Numeric(5, 2), nullable=False),
        sa.Column("tyLeChuyenGia", sa.Numeric(5, 2), nullable=False),
        sa.Column("tyLeNenTang", sa.Numeric(5, 2), nullable=False),
        sa.Column("ngayHieuLuc", sa.DateTime(), nullable=False),
        sa.Column(
            "trangThai",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'DRAFT'"),
        ),
        sa.Column("ghiChu", sa.Text(), nullable=True),
        sa.Column(
            "maNguoiTao",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="SET NULL"),
            nullable=True,
        ),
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
        sa.UniqueConstraint("phienBan", name="uq_ChinhSachHoaHong_phienBan"),
        sa.CheckConstraint('"phienBan" >= 1', name="ck_ChinhSachHoaHong_phienBan_positive"),
        sa.CheckConstraint(
            "\"trangThai\" IN ('DRAFT', 'ACTIVE', 'RETIRED')",
            name="ck_ChinhSachHoaHong_trangThai",
        ),
        sa.CheckConstraint(
            '"tyLeNhaPhatTrien" >= 0 AND "tyLeNhaPhatTrien" <= 100 '
            'AND "tyLeChuyenGia" >= 0 AND "tyLeChuyenGia" <= 100 '
            'AND "tyLeNenTang" >= 0 AND "tyLeNenTang" <= 100 '
            'AND ("tyLeNhaPhatTrien" + "tyLeChuyenGia" + "tyLeNenTang") = 100.00',
            name="ck_ChinhSachHoaHong_sum_100",
        ),
    )
    op.create_index(
        "uq_ChinhSachHoaHong_active_effective",
        "ChinhSachHoaHong",
        ["ngayHieuLuc"],
        unique=True,
        postgresql_where=sa.text("\"trangThai\" = 'ACTIVE'"),
    )
    op.create_index(
        "ix_ChinhSachHoaHong_status_effective",
        "ChinhSachHoaHong",
        ["trangThai", "ngayHieuLuc"],
    )

    op.create_table(
        "QuyenHuongHoaHong",
        sa.Column("maQuyenHuong", sa.Integer(), primary_key=True),
        sa.Column(
            "maKhoaHoc",
            sa.Integer(),
            sa.ForeignKey("KhoaHoc.maKhoaHoc", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maChuyenGia",
            sa.Integer(),
            sa.ForeignKey("ChuyenGia.maChuyenGia", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maDanhGia",
            sa.Integer(),
            sa.ForeignKey("DanhGiaChuyenGia.maDanhGia", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "phienBanNoiDung",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "trangThai",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
        sa.Column("hieuLucTu", sa.DateTime(), nullable=False),
        sa.Column("hieuLucDen", sa.DateTime(), nullable=True),
        sa.Column(
            "ngayTao",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')"),
        ),
        sa.UniqueConstraint("maDanhGia", name="uq_QuyenHuongHoaHong_maDanhGia"),
        sa.CheckConstraint(
            '"phienBanNoiDung" >= 1',
            name="ck_QuyenHuongHoaHong_phienBan_positive",
        ),
        sa.CheckConstraint(
            "\"trangThai\" IN ('ACTIVE', 'SUPERSEDED', 'REVOKED')",
            name="ck_QuyenHuongHoaHong_trangThai",
        ),
        sa.CheckConstraint(
            '"hieuLucDen" IS NULL OR "hieuLucDen" >= "hieuLucTu"',
            name="ck_QuyenHuongHoaHong_hieuLuc_range",
        ),
    )
    op.create_index(
        "uq_QuyenHuongHoaHong_active_course",
        "QuyenHuongHoaHong",
        ["maKhoaHoc"],
        unique=True,
        postgresql_where=sa.text("\"trangThai\" = 'ACTIVE'"),
    )
    op.create_index(
        "ix_QuyenHuongHoaHong_course_effective",
        "QuyenHuongHoaHong",
        ["maKhoaHoc", "hieuLucTu"],
    )
    op.create_index(
        "ix_QuyenHuongHoaHong_expert_status",
        "QuyenHuongHoaHong",
        ["maChuyenGia", "trangThai"],
    )

    op.create_table(
        "PhanChiaDoanhThu",
        sa.Column("maPhanChia", sa.Integer(), primary_key=True),
        sa.Column(
            "maChiTietDonHang",
            sa.Integer(),
            sa.ForeignKey("ChiTietDonHang.maChiTietDonHang", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maDonHang",
            sa.Integer(),
            sa.ForeignKey("DonHang.maDonHang", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maThanhToan",
            sa.Integer(),
            sa.ForeignKey("ThanhToan.maThanhToan", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maSuKienThanhToan",
            sa.Integer(),
            sa.ForeignKey("SuKienThanhToan.maSuKien", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "maHoanTien",
            sa.Integer(),
            sa.ForeignKey("HoanTienNgoaiLe.maHoanTien", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "maPhanChiaGoc",
            sa.Integer(),
            sa.ForeignKey("PhanChiaDoanhThu.maPhanChia", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "maChinhSach",
            sa.Integer(),
            sa.ForeignKey("ChinhSachHoaHong.maChinhSach", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "maQuyenHuong",
            sa.Integer(),
            sa.ForeignKey("QuyenHuongHoaHong.maQuyenHuong", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("vaiTroHuong", sa.String(length=20), nullable=False),
        sa.Column(
            "maNguoiHuong",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("loaiButToan", sa.String(length=30), nullable=False),
        sa.Column("moiTruongThanhToan", sa.String(length=20), nullable=False),
        sa.Column("soTienCoSo", sa.Numeric(12, 0), nullable=False),
        sa.Column("tyLeApDung", sa.Numeric(5, 2), nullable=False),
        sa.Column("soTienPhanChia", sa.Numeric(12, 0), nullable=False),
        sa.Column("lyDoKhongCoChuyenGia", sa.String(length=40), nullable=True),
        sa.Column("khoaChongTrung", sa.String(length=128), nullable=False),
        sa.Column(
            "ngayTao",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')"),
        ),
        sa.UniqueConstraint("khoaChongTrung", name="uq_PhanChiaDoanhThu_khoaChongTrung"),
        sa.CheckConstraint(
            "\"vaiTroHuong\" IN ('PROVIDER', 'EXPERT', 'PLATFORM')",
            name="ck_PhanChiaDoanhThu_vaiTroHuong",
        ),
        sa.CheckConstraint(
            "\"loaiButToan\" IN ('SALE_RECOGNITION', 'REFUND_REVERSAL')",
            name="ck_PhanChiaDoanhThu_loaiButToan",
        ),
        sa.CheckConstraint(
            "\"moiTruongThanhToan\" IN ('SANDBOX', 'LIVE')",
            name="ck_PhanChiaDoanhThu_moiTruongThanhToan",
        ),
        sa.CheckConstraint(
            '"soTienCoSo" > 0',
            name="ck_PhanChiaDoanhThu_soTienCoSo_positive",
        ),
        sa.CheckConstraint(
            '"tyLeApDung" >= 0 AND "tyLeApDung" <= 100',
            name="ck_PhanChiaDoanhThu_tyLeApDung_bounds",
        ),
        sa.CheckConstraint(
            '"lyDoKhongCoChuyenGia" IS NULL OR "lyDoKhongCoChuyenGia" IN (\'NO_ELIGIBLE_EXPERT\')',
            name="ck_PhanChiaDoanhThu_lyDoKhongCoChuyenGia",
        ),
        sa.CheckConstraint(
            '("loaiButToan" = \'SALE_RECOGNITION\' AND "soTienPhanChia" >= 0 AND "maPhanChiaGoc" IS NULL) '
            'OR ("loaiButToan" = \'REFUND_REVERSAL\' AND "soTienPhanChia" <= 0 '
            'AND "maPhanChiaGoc" IS NOT NULL AND "maHoanTien" IS NOT NULL)',
            name="ck_PhanChiaDoanhThu_entry_sign_and_refs",
        ),
    )
    op.create_index(
        "ix_PhanChiaDoanhThu_recipient_env_created",
        "PhanChiaDoanhThu",
        ["maNguoiHuong", "vaiTroHuong", "moiTruongThanhToan", "ngayTao"],
    )
    op.create_index("ix_PhanChiaDoanhThu_order", "PhanChiaDoanhThu", ["maDonHang"])
    op.create_index("ix_PhanChiaDoanhThu_order_item", "PhanChiaDoanhThu", ["maChiTietDonHang"])
    op.create_index("ix_PhanChiaDoanhThu_refund", "PhanChiaDoanhThu", ["maHoanTien"])
    op.create_index("ix_PhanChiaDoanhThu_policy", "PhanChiaDoanhThu", ["maChinhSach"])
    op.create_index("ix_PhanChiaDoanhThu_original", "PhanChiaDoanhThu", ["maPhanChiaGoc"])

    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_phanchiadoanhthu_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'PhanChiaDoanhThu is an immutable financial ledger; % is prohibited.', TG_OP;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER trg_phanchiadoanhthu_immutable
        BEFORE UPDATE OR DELETE ON "PhanChiaDoanhThu"
        FOR EACH ROW
        EXECUTE FUNCTION prevent_phanchiadoanhthu_mutation();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_phanchiadoanhthu_immutable ON "PhanChiaDoanhThu";
        DROP FUNCTION IF EXISTS prevent_phanchiadoanhthu_mutation();
        """
    )
    op.drop_index("ix_PhanChiaDoanhThu_original", table_name="PhanChiaDoanhThu")
    op.drop_index("ix_PhanChiaDoanhThu_policy", table_name="PhanChiaDoanhThu")
    op.drop_index("ix_PhanChiaDoanhThu_refund", table_name="PhanChiaDoanhThu")
    op.drop_index("ix_PhanChiaDoanhThu_order_item", table_name="PhanChiaDoanhThu")
    op.drop_index("ix_PhanChiaDoanhThu_order", table_name="PhanChiaDoanhThu")
    op.drop_index("ix_PhanChiaDoanhThu_recipient_env_created", table_name="PhanChiaDoanhThu")
    op.drop_table("PhanChiaDoanhThu")

    op.drop_index("ix_QuyenHuongHoaHong_expert_status", table_name="QuyenHuongHoaHong")
    op.drop_index("ix_QuyenHuongHoaHong_course_effective", table_name="QuyenHuongHoaHong")
    op.drop_index("uq_QuyenHuongHoaHong_active_course", table_name="QuyenHuongHoaHong")
    op.drop_table("QuyenHuongHoaHong")

    op.drop_index("ix_ChinhSachHoaHong_status_effective", table_name="ChinhSachHoaHong")
    op.drop_index("uq_ChinhSachHoaHong_active_effective", table_name="ChinhSachHoaHong")
    op.drop_table("ChinhSachHoaHong")
