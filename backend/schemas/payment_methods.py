"""Pydantic schemas for GĐ6.5H.1 Saved Payment Methods & VNPay Tokenization (strict metadata-only outputs)."""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class SavedPaymentMethodResponse(BaseModel):
    """Safe metadata-only view of PhuongThucThanhToan. NEVER includes raw token or ciphertext."""

    maPhuongThucThanhToan: int
    congThanhToan: str
    moiTruongThanhToan: str
    soTheChe: str
    maNganHang: str | None = None
    loaiThe: str | None = None
    laMacDinh: bool
    trangThai: str
    thoiDiemDongYLuu: datetime
    ngayTao: datetime
    ngayThuHoi: datetime | None = None


class SavedPaymentMethodListResponse(BaseModel):
    paymentMode: str
    items: list[SavedPaymentMethodResponse]


class LinkPaymentMethodRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dongYLuuPhuongThuc: bool = Field(
        ..., description="Bắt buộc người dùng chủ động đồng ý lưu phương thức thanh toán."
    )
    maNganHang: str | None = Field(default=None, max_length=32)
    loaiThe: str = Field(default="01", pattern="^(01|02)$")
    phienBanChinhSachLuu: str = Field(default="v1.0-sandbox", min_length=2, max_length=32)


class LinkPaymentMethodResponse(BaseModel):
    redirectUrl: str
    txnRef: str
    congThanhToan: str
    moiTruongThanhToan: str
    ghiChu: str


class RemovePaymentMethodResponse(BaseModel):
    maPhuongThucThanhToan: int
    trangThai: str
    redirectUrl: str | None = None
    thongDiep: str


class PaymentMethodVnpayReturnResponse(BaseModel):
    signatureValid: bool
    command: str | None = None
    outcome: str  # LINKED | REMOVED | CANCELLED | FAILED
    vnpResponseCode: str | None = None
    thongDiep: str
    method: SavedPaymentMethodResponse | None = None
