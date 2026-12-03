# EDUSUGGEST — GĐ6.3E: BÁO CÁO TỐI ƯU HÓA CHẤT LƯỢNG GỢI Ý (TF-IDF & COSINE SIMILARITY)

- **Ngày thực hiện:** 2026-11-27
- **Hệ thống chính thức:** `EduSuggest` (`120` khóa học / `100` khóa công khai `APPROVED+VISIBLE`, `421` bài học, `243` tài liệu / `226` công khai, `36` bảng, revision `a7b8c9d0e1f2`)
- **Phạm vi thuật toán:** Giữ nguyên nền tảng **TF-IDF + Cosine Similarity** (không đổi kiến trúc sang collaborative filtering/deep learning), bổ sung cờ `RECOMMENDATION_ENGINE_VERSION=v2|v1` cho phép rollback tức thì.
- **Dữ liệu & Biểu đồ thực nghiệm:**
  - [`recommendation-optimization-ablation.json`](./recommendation-optimization-ablation.json)
  - [`recommendation-optimization-ablation.csv`](./recommendation-optimization-ablation.csv)
  - [`charts/ablation_study_v1_vs_v2.png`](./charts/ablation_study_v1_vs_v2.png)
  - [`charts/baseline_comparison_v2_track7.png`](./charts/baseline_comparison_v2_track7.png)

---

## 1. Kiểm toán nguyên nhân gốc rễ của Baseline (`v1`)

Kiểm toán trực tiếp [`backend/service/content_recommendation.py`](../../backend/service/content_recommendation.py) và dữ liệu thật trên `EduSuggest` (READ ONLY) chứng minh **5 nguyên nhân gốc rễ**:

1. **Nhiễu từ vựng giáo dục phổ biến (`95%–100%` Document Frequency):** 35 token phổ biến nhất xuất hiện ở `95–100/100` khóa học công khai (*"mục"*, *"tiêu"*, *"tập"*, *"cốt"*, *"lõi"*, *"động"*: `100%`; *"dụng"*, *"cấu"*, *"hình"*, *"khai"*, *"lý"*: `99%`; *"thiết"*, *"kế"*, *"kiến"*, *"trúc"*, *"xây"*, *"dựng"*: `95–96%`). Baseline `v1` không có `max_df` và không lọc boilerplate sư phạm nên mọi khóa học đều chia sẻ cùng nhóm từ này với `IDF ≈ 0.693`.
2. **Mất thuật ngữ CNTT chuyên ngành:** Regex `[^\W_]+` cắt hỏng `C++` → `c` (bị loại vì độ dài 1), `C#` → `c`, `.NET`, `Node.js`, `Next.js`, `UI/UX`, `CI/CD`, `Vue 3`.
3. **Thiếu Bigram tiếng Việt:** Tiếng Việt là ngôn ngữ từ ghép (*"máy học"*, *"dữ liệu"*, *"giao diện"*, *"đám mây"*, *"kiểm thử"*); tách unigram rời rạc làm mất ngữ nghĩa miền.
4. **Trọng số phi nội dung (`duration`/`price`/`level`) lấn át Cosine nhỏ & bất đối xứng sublinear TF:** Trong `v1`, khi `text_score ≈ 0.08`, đóng góp `0.60 × 0.08 = 0.048` bị lấn át bởi `duration (0.06) + price (0.06) + level (0.08) = 0.20` (vì đa số khóa học cùng khoảng giá 399k–599k và thời lượng 15–30h). Đồng thời công thức `_vector()` có điểm gãy tại `frequency >= 1` giữa hồ sơ người dùng và ứng viên.
5. **Phát hiện khoa học về bộ nhãn lịch sử GĐ6.3D (`PERSONA_DOMAIN_CATEGORIES`):** Kiểm tra trực tiếp bảng `DangKyKhoaHoc` cho thấy lịch sử ghi danh của 7 `official_persona_*` bị gán chéo danh mục so với tên tài khoản (ví dụ `official_persona_frontend` ghi danh Backend Node.js, NLP, Manual Testing, IoT ESP32 — **0 khóa Frontend**; `official_persona_mobile` ghi danh SQL, Power BI, Dynamic Programming — **0 khóa Mobile**). Do đó mọi thuật toán dựa trên nội dung khi đối chiếu với `PERSONA_DOMAIN_CATEGORIES` đều bị trần cấu trúc thấp dù gợi ý đúng với lịch sử ghi danh thực tế.

---

## 2. Thuật toán trước (`v1`) và sau tối ưu (`v2` — Cấu hình D được chọn)

| Thành phần | Baseline (`v1`) | Optimized (`v2` — Stage D) |
| --- | --- | --- |
| Tiền xử lý & Chuẩn hóa CNTT | HTML/URL strip + NFC + `[^\W_]+` | HTML/URL strip + NFC + bảo toàn `C++`, `C#`, `.NET`, `Node.js`, `Next.js`, `React`, `Vue`, `SQL`, `UI/UX`, `CI/CD`, `Docker`, `K8s`, `Flutter`... (`tech_*`) + Unicode `[^\W]+` |
| Stopwords & `max_df` | 64 stopwords cơ bản, không có `max_df` | Mở rộng boilerplate giáo dục VN/EN + `max_df = 0.65` (cho corpus `>= 10`, giữ nguyên `tech_*`) |
| N-gram | Chỉ Unigram | Unigram (`1.0`) + Bigram (`0.65`, tiền tố `__bigram__`) |
| TF-IDF Scaling | `1 + log(f)` nếu `f >= 1` else `f` | Smooth sublinear đồng nhất: `log1p(10 * f) * (log((N+1)/(df+1)) + 1)` |
| Trọng số trường Khóa học | `title=0.40, desc=0.30, cat=0.10, lessons=0.15, mat=0.05` | **`title=0.45, cat=0.25, desc=0.20, lessons=0.08, mat=0.02`** |
| Trọng số trường Tài liệu | `title=0.40, desc=0.30, cat=0.10, lessons=0.15, mat=0.05` | **`title=0.45, cat=0.28, desc=0.17, lessons=0.05, mat=0.05`** |
| Trọng số điểm tổng hợp Khóa học | `text=0.60, cat=0.20, level=0.08, dur=0.06, price=0.06` | **`text=0.72, cat=0.22, level=0.04, dur=0.01, price=0.01`** |
| Trọng số điểm tổng hợp Tài liệu | `text=0.70, cat=0.30` | **`text=0.72, cat=0.28`** + tái sử dụng `precomputed_terms` từ cache |
| Hồ sơ người dùng (`_user_signals`) | `1 + progress + completed` | Giảm trọng số giao dịch `SANDBOX_PURCHASE` chưa học (`tienDo=0`, `0` bài hoàn thành → `0.35`); cộng/giảm theo `LichSuHocTap.danhGia` khi có (`>=4`: `+0.25`, `<=2`: `×0.70`) |

---

## 3. Ablation Study (Chống rò rỉ dữ liệu 50/50 Split + 7-Track Nhất quán + Lịch sử GĐ6.3D)

- **Thiết lập chống data leakage:** Chia đôi `100` khóa học công khai thành **Validation (`VAL50`, 50 khóa chẵn)** để chọn cấu hình và **Held-Out Test (`TEST50`, 50 khóa lẻ)** không dùng để tinh chỉnh — đánh giá bằng **Pure TF-IDF Cosine Retrieval** (không dùng điểm thưởng `category_id`). Đồng thời đánh giá trên **7 Track nhất quán miền (`TRACK7`)** và giữ nguyên **bộ lịch sử GĐ6.3D (`HIST7`)**.

| Giai đoạn Ablation | VAL50 P@5 | VAL50 NDCG@5 | TEST50 P@5 | TEST50 R@5 | TEST50 F1@5 | TEST50 NDCG@5 | TEST50 MRR@5 | TRACK7 C-P@5 | TRACK7 C-P@10 | TRACK7 C-NDCG@10 | TRACK7 Cov@10 | HIST7 C-P@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A. Baseline (`v1`)** | `0.3400` | `0.5100` | `0.4320` | `0.6717` | `0.5258` | `0.6358` | `0.7687` | `0.7714` | `0.5143` | `0.6262` | `42.0%` | `0.1429` |
| **B. A + Preprocess + `max_df` + Sublinear** | `0.4520` | `0.6670` | `0.5280` | `0.8250` | `0.6439` | `0.7640` | `0.8023` | `0.7714` | `0.5286` | `0.6350` | `44.0%` | `0.2286` |
| **C. B + Bigrams** | `0.5240` | `0.7549` | `0.5680` | `0.8917` | `0.6940` | `0.8196` | `0.8183` | `0.6286` | `0.4857` | `0.5910` | `40.0%` | `0.2286` |
| **D. C + Field Weighting (`v2` ĐƯỢC CHỌN)** | **`0.6000`** | **`0.8892`** | **`0.6240`** | **`0.9767`** | **`0.7615`** | **`0.9259`** | **`0.9133`** | **`0.7714`** | **`0.5857`** | **`0.6728`** | **`46.0%`** | **`0.1714`** |
| **E. D + L2 Signal Normalization** | `0.6000` | `0.8892` | `0.6240` | `0.9767` | `0.7615` | `0.9259` | `0.9133` | `0.7429` | `0.5714` | `0.6677` | `49.0%` | `0.2286` |

- **Quyết định khoa học dựa trên bằng chứng:** Chọn **Stage D (`v2`)** — cải thiện vượt trội trên tập Test độc lập `TEST50` (**P@5 `+44.4%`**, **R@5 `+45.4%`**, **F1@5 `+44.8%`**, **NDCG@5 `+45.6%`**, **MRR@5 `+18.8%`**), nâng `TRACK7` Course P@10 từ `0.5143 → 0.5857` (`+13.9%`), Catalog Coverage@10 từ `42.0% → 46.0%` (`+4.0pp`), Material P@5 đạt `1.0000` / P@10 đạt `0.9857`. **Loại bỏ L2 Signal Normalization (Stage E)** vì làm giảm nhẹ `TRACK7` P@5 (`0.7714 → 0.7429`) và P@10 (`0.5857 → 0.5714`).

---

## 4. So sánh với Baselines (Track7 — 7 Track Nhất quán miền)

| Thuật toán | Course P@5 | Course NDCG@5 | Course MRR@5 | Coverage@10 (1 lần chạy) | Coverage@10 (Hợp 20 seeds) |
| --- | ---: | ---: | ---: | ---: | ---: |
| **TF-IDF + Cosine `v2` (Selected D)** | **`0.7714`** | **`0.8154`** | **`1.0000`** | **`46.0%`** | — |
| TF-IDF + Cosine `v1` (Baseline A) | `0.7714` | `0.8306` | `1.0000` | `42.0%` | — |
| Popularity Baseline | `0.2286` | `0.2461` | `0.3333` | `12.0%` | — |
| Random Baseline (20 seeds cố định) | `0.1771` | `0.1751` | `0.3149` | `51.15%` (TB/seed) | `100.0%` (không so sánh trực tiếp với 1 lần chạy) |
| Latest Baseline | `0.0000` | `0.0000` | `0.0000` | `10.0%` | — |

---

## 5. Hiệu năng, Kiểm thử & Nghiệm thu trực tiếp trên Production `5173`/`8000`

- **Kiểm thử tự động trọng tâm:** `14/14 PASS` (`test_content_recommendation.py`, `test_phase63_cache_and_metrics.py`, `test_phase62_perf_and_public_course.py`).
- **Warm Latency thực tế trên `http://127.0.0.1:8000` (đo 24 request ấm trên 8 Official Personas):**
  - `/api/recommendations/courses`: **`p50 = 81.84 ms`** (giảm `19.5%` so với baseline `101.71 ms`), **`p95 = 114.90 ms`** (đạt mục tiêu `< 300 ms`).
  - `/api/recommendations/materials`: **`p50 = 82.08 ms`**, **`p95 = 119.19 ms`**.
- **An toàn hiển thị & Nghiệm thu 8 Persona trên `8000`:** `hidden_leaks = 0` (khóa `#31` & tài liệu `#132` không rò rỉ); `7/7` persona có lịch sử dùng `content_based` bám sát lịch sử ghi danh thực tế (ví dụ `official_persona_ai` gợi ý *Machine Learning với Scikit-learn*, *Clustering và học không giám sát*; `official_persona_mobile` gợi ý *Excel & SQL*, *Python Pandas*, *PostgreSQL* khớp đúng lịch sử SQL/Power BI đã ghi danh); `official_persona_new` (cold-start) trả `latest` (*Python nhập môn*, *C căn bản*, *Java căn bản*).

---

## 6. Hạn chế khoa học & Cơ chế Rollback tức thì

- **Hạn chế:** Đánh giá dựa trên dữ liệu ngoại tuyến của Official Dataset V2 (`100` khóa công khai, `226` tài liệu công khai) và nhãn liên quan theo danh mục; lịch sử ghi danh của 7 `official_persona_*` ban đầu bị gán chéo danh mục so với tên persona. Khi có clickstream thực tế, cần đánh giá trực tuyến (CTR, Completion Rate).
- **Rollback tức thì (< 5 giây, không cần migration hay sửa code):** Đặt biến môi trường `RECOMMENDATION_ENGINE_VERSION=v1` trong [`backend/scripts/start_production_with_vnpay_sandbox.ps1`](../../backend/scripts/start_production_with_vnpay_sandbox.ps1) và khởi động lại Backend `8000` — fingerprint cache tự động làm mới theo phiên bản động cơ.
