import api from '@/service/api'

export async function fetchMyPaymentMethods() {
  const { data } = await api.get('/payment-methods')
  return data
}

export async function linkPaymentMethod({
  dongYLuuPhuongThuc = true,
  maNganHang = null,
  loaiThe = '01',
  phienBanChinhSachLuu = 'v1.0-sandbox',
} = {}) {
  const { data } = await api.post('/payment-methods/link', {
    dongYLuuPhuongThuc,
    maNganHang,
    loaiThe,
    phienBanChinhSachLuu,
  })
  return data
}

export async function setDefaultPaymentMethod(methodId) {
  const { data } = await api.patch(`/payment-methods/${methodId}/default`)
  return data
}

export async function removePaymentMethod(methodId) {
  const { data } = await api.delete(`/payment-methods/${methodId}`)
  return data
}

export async function verifyPaymentMethodVnpayReturn(queryParams) {
  const { data } = await api.get('/payment-methods/vnpay/return', {
    params: queryParams,
  })
  return data
}
