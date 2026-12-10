"""GĐ6.5H.1: Saved Payment Methods & VNPay Tokenization (f6a7b8c9d0e1 -> a7b8c9d0e1f2).

Additive migration (35 -> 36 tables):
- Creates table `PhuongThucThanhToan` with AES-256-GCM encrypted token storage,
  purpose-separated HMAC-SHA256 `tokenFingerprint`, strict gateway/environment
  consistency, partial unique index enforcing at most ONE ACTIVE default method
  per (user, payment_environment), and explicit storage consent metadata.
- Adds nullable FK `ThanhToan.maPhuongThuc` (`ON DELETE SET NULL`) so unlinking
  a saved payment method NEVER affects historical orders/payments/enrollments.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "a7b8c9d0e1f2"
down_revision = "f6a7b8c9d0e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "PhuongThucThanhToan",
        sa.Column("maPhuongThucThanhToan", sa.Integer(), primary_key=True),
        sa.Column(
            "maNguoiDung",
            sa.Integer(),
            sa.ForeignKey("NguoiDung.maNguoiDung", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("congThanhToan", sa.String(length=30), nullable=False),
        sa.Column("moiTruongThanhToan", sa.String(length=20), nullable=False),
        sa.Column("maMerchant", sa.String(length=32), nullable=False),
        sa.Column("appUserId", sa.String(length=64), nullable=False),
        sa.Column("tokenMaHoa", sa.Text(), nullable=False),
        sa.Column("tokenFingerprint", sa.String(length=64), nullable=False),
        sa.Column(
            "phienBanKhoaMaHoa",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'v1'"),
        ),
        sa.Column("soTheChe", sa.String(length=32), nullable=False),
        sa.Column("maNganHang", sa.String(length=32), nullable=True),
        sa.Column("loaiThe", sa.String(length=20), nullable=True),
        sa.Column(
            "laMacDinh",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "trangThai",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
        sa.Column("thoiDiemDongYLuu", sa.DateTime(), nullable=False),
        sa.Column(
            "phienBanChinhSachLuu",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'v1.0-sandbox'"),
        ),
        sa.Column("ngayThuHoi", sa.DateTime(), nullable=True),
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
        sa.CheckConstraint(
            "\"congThanhToan\" IN ('VNPAY_SANDBOX', 'VNPAY_LIVE')",
            name="ck_PhuongThucThanhToan_congThanhToan",
        ),
        sa.CheckConstraint(
            "\"moiTruongThanhToan\" IN ('SANDBOX', 'LIVE')",
            name="ck_PhuongThucThanhToan_moiTruongThanhToan",
        ),
        sa.CheckConstraint(
            "((\"congThanhToan\" = 'VNPAY_SANDBOX' AND \"moiTruongThanhToan\" = 'SANDBOX') OR "
            "(\"congThanhToan\" = 'VNPAY_LIVE' AND \"moiTruongThanhToan\" = 'LIVE'))",
            name="ck_PhuongThucThanhToan_gateway_env_consistent",
        ),
        sa.CheckConstraint(
            "\"trangThai\" IN ('ACTIVE', 'REVOKING', 'REVOKED', 'EXPIRED', 'UNAVAILABLE')",
            name="ck_PhuongThucThanhToan_trangThai",
        ),
    )

    op.create_index(
        "uq_PhuongThucThanhToan_one_default_per_user_env",
        "PhuongThucThanhToan",
        ["maNguoiDung", "moiTruongThanhToan"],
        unique=True,
        postgresql_where=sa.text("\"laMacDinh\" = true AND \"trangThai\" = 'ACTIVE'"),
    )
    op.create_index(
        "uq_PhuongThucThanhToan_active_fingerprint",
        "PhuongThucThanhToan",
        ["maNguoiDung", "moiTruongThanhToan", "tokenFingerprint"],
        unique=True,
        postgresql_where=sa.text("\"trangThai\" IN ('ACTIVE', 'REVOKING')"),
    )
    op.create_index(
        "ix_PhuongThucThanhToan_user_env_status",
        "PhuongThucThanhToan",
        ["maNguoiDung", "moiTruongThanhToan", "trangThai"],
    )

    op.add_column(
        "ThanhToan",
        sa.Column(
            "maPhuongThuc",
            sa.Integer(),
            sa.ForeignKey("PhuongThucThanhToan.maPhuongThucThanhToan", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_ThanhToan_maPhuongThuc", "ThanhToan", ["maPhuongThuc"])


def downgrade() -> None:
    op.drop_index("ix_ThanhToan_maPhuongThuc", table_name="ThanhToan")
    op.drop_column("ThanhToan", "maPhuongThuc")
    op.drop_index("ix_PhuongThucThanhToan_user_env_status", table_name="PhuongThucThanhToan")
    op.drop_index("uq_PhuongThucThanhToan_active_fingerprint", table_name="PhuongThucThanhToan")
    op.drop_index("uq_PhuongThucThanhToan_one_default_per_user_env", table_name="PhuongThucThanhToan")
    op.drop_table("PhuongThucThanhToan")
