/**
 * Shared customer support configuration & authentic platform guide/FAQ content.
 * Single source of truth for Header, Footer, Floating Support Widget, and Guide Modal.
 */
export const SUPPORT_CONTACT = Object.freeze({
  name: 'Trần Thanh Vỹ',
  phoneRaw: '0395492269',
  phoneDisplay: '0395 492 269',
  zaloUrl: 'https://zalo.me/0395492269',
  title: 'Hỗ trợ & tư vấn học tập',
  greeting:
    'Xin chào! Cần tư vấn chọn khóa học, hướng dẫn đăng ký hoặc hỗ trợ kỹ thuật trên EduSuggest-UTE? Bạn có thể nhắn trực tiếp qua Zalo bên dưới.',
})

export const PLATFORM_GUIDE_STEPS = Object.freeze([
  {
    id: 'register',
    title: '1. Cách đăng ký tài khoản',
    summary:
      'Nhấn nút Đăng ký ở góc trên bên phải, điền họ tên, tên tài khoản, email và mật khẩu (hoặc đăng ký nhanh bằng tài khoản Google) để tạo tài khoản học viên miễn phí.',
  },
  {
    id: 'search',
    title: '2. Cách tìm kiếm khóa học',
    summary:
      'Nhập từ khóa công nghệ (Python, Vue, SQL, DevOps...) vào thanh tìm kiếm trên Header, hoặc mở mục Danh mục khóa học để lọc theo lĩnh vực chuyên môn, trình độ và học phí.',
  },
  {
    id: 'free-course',
    title: '3. Cách đăng ký khóa học miễn phí',
    summary:
      'Chọn mục Khóa học miễn phí trên thanh điều hướng, mở chi tiết khóa học mong muốn và nhấn Đăng ký học ngay (sau khi đăng nhập) để vào học lập tức không cần thanh toán.',
  },
  {
    id: 'paid-course',
    title: '4. Cách mua khóa học trả phí',
    summary:
      'Thêm khóa học vào Giỏ hàng hoặc chọn Mua ngay trên trang chi tiết khóa học, sau đó thanh toán an toàn qua cổng VNPAY. Quyền học được kích hoạt tự động sau khi thanh toán xác nhận thành công.',
  },
  {
    id: 'continue-learning',
    title: '5. Cách tiếp tục học tập',
    summary:
      'Truy cập mục Học tập của tôi để xem tiến độ từng khóa học, tiếp tục bài giảng gần nhất, theo dõi lịch sử học tập và hoàn thành bài kiểm tra ở những khóa có hỗ trợ.',
  },
  {
    id: 'materials',
    title: '6. Cách sử dụng tài liệu học tập',
    summary:
      'Mở mục Tài liệu học tập để tra cứu giáo trình, slide, bài tập và mã nguồn công khai theo danh mục hoặc định dạng mà không bắt buộc đăng ký khóa học trước.',
  },
  {
    id: 'recommendations',
    title: '7. Cách nhận gợi ý khóa học',
    summary:
      'Sau khi đăng nhập và tương tác với các khóa học, hệ thống gợi ý cá nhân hóa (TF-IDF) tại mục Gợi ý sẽ đề xuất những khóa học phù hợp với sở thích và lĩnh vực bạn đang quan tâm.',
  },
  {
    id: 'support',
    title: '8. Cách liên hệ hỗ trợ',
    summary:
      'Nhấn vào nút Zalo hỗ trợ ở thanh điều hướng, chân trang hoặc góc phải màn hình để nhắn tin trực tiếp cho Trần Thanh Vỹ qua số 0395 492 269.',
  },
])

export const PLATFORM_FAQS = Object.freeze([
  {
    question: 'Tôi chưa đăng nhập có xem trước được danh sách khóa học và tài liệu không?',
    answer:
      'Có. Khách chưa đăng nhập vẫn có thể tìm kiếm, duyệt toàn bộ khóa học công khai và thư viện tài liệu mở. Bạn chỉ cần đăng nhập khi đăng ký học, mua khóa học, lưu tiến độ hoặc xem gợi ý cá nhân hóa.',
  },
  {
    question: 'Nội dung khóa học trên EduSuggest-UTE có được kiểm duyệt không?',
    answer:
      'Có. Mọi khóa học và tài liệu học tập đều phải trải qua quy trình thẩm định học thuật bởi Chuyên gia kiểm duyệt và chỉ Nhà phát triển đã được phê duyệt chuyên môn mới được xuất bản trong lĩnh vực đó.',
  },
  {
    question: 'Sau khi thanh toán VNPAY xong tôi vào học ở đâu?',
    answer:
      'Ngay khi hệ thống xác nhận thanh toán thành công, khóa học sẽ xuất hiện trong mục Học tập của tôi và Khóa học của tôi để bạn vào học ngay lập tức.',
  },
  {
    question: 'Làm sao để trở thành Nhà phát triển khóa học trên EduSuggest-UTE?',
    answer:
      'Sau khi đăng nhập tài khoản học viên, mở menu tài khoản và chọn Hợp tác cùng EduSuggest-UTE để gửi hồ sơ đăng ký kèm lĩnh vực chuyên môn mong muốn cho Quản trị viên xét duyệt.',
  },
])
