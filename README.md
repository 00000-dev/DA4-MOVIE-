# MovieMatch – Hệ thống khám phá và gợi ý phim

## 1. Giới thiệu

**MovieMatch** là hệ thống hỗ trợ người dùng tìm kiếm, khám phá và nhận gợi ý phim dựa trên sở thích cá nhân. Dự án được xây dựng trong khuôn khổ Đồ án 4, ứng dụng kỹ thuật học máy để phân tích dữ liệu đánh giá phim và tìm ra những bộ phim có mức độ tương đồng cao.

Hệ thống cung cấp các chức năng:
- Tìm kiếm phim theo tên.
- Gợi ý phim tương tự.
- Khám phá danh sách phim.
- Xem thông tin chi tiết, hình ảnh và nội dung phim.
- Đăng nhập và sử dụng tài khoản.
- Lưu phim yêu thích.
- Đánh giá phim.
- Theo dõi lịch sử hoạt động.

## 2. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ lập trình | Python |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Cơ sở dữ liệu | PostgreSQL |
| Thư viện xử lý dữ liệu | Pandas, NumPy |
| Mô hình gợi ý | Item-Item Collaborative Filtering |
| Nguồn dữ liệu | MovieLens Latest Small |
| API thông tin phim | TMDB API |
| Triển khai trực tuyến | Render |

## 3. Dữ liệu

Dự án sử dụng bộ dữ liệu MovieLens Latest Small, bao gồm:
- 100.000 lượt đánh giá phim.
- Khoảng 9.000 bộ phim.
- Khoảng 600 người dùng.
- Khoảng 3.600 thẻ mô tả (tags).

Các tệp dữ liệu được sử dụng để xây dựng thông tin phim, ma trận đánh giá và tính toán độ tương đồng giữa các bộ phim.

## 4. Mô hình gợi ý phim

MovieMatch sử dụng phương pháp Item-Item Collaborative Filtering.

Mô hình xác định mức độ tương đồng giữa hai bộ phim dựa trên hành vi đánh giá của những người dùng đã xem cả hai phim.

Các kỹ thuật chính:
- Adjusted Cosine Similarity: điều chỉnh đánh giá theo mức đánh giá trung bình của từng người dùng.
- Significance Weighting: điều chỉnh độ tương đồng dựa trên số lượng người dùng cùng đánh giá hai phim.
- Lựa chọn tối đa 20 phim tương tự để hiển thị kết quả gợi ý.

## 5. Cấu trúc dự án

```text
DA4_VSCode/
│
├── main.py
├── database.py
├── index.html
├── requirements.txt
├── schema.sql
├── setup_da4.py
├── load_database.py
├── train.py
├── fetch_tmdb_posters.py
├── migration_gender.sql
├── check_columns.py
├── check_posters.py
├── README.md
├── start.cmd
│
├── .env                 # Không đưa lên GitHub
├── .gitignore
└── .venv/               # Môi trường ảo
```

## 6. Cài đặt và chạy chương trình

### Yêu cầu

- Python 3.10 trở lên.
- PostgreSQL.
- Git.

### Bước 1. Tải mã nguồn

```bash
git clone https://github.com/00000-dev/DA4-MOVIE-.git
cd DA4-MOVIE-
```

### Bước 2. Tạo môi trường ảo

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Bước 3. Cài đặt thư viện

```bash
pip install -r requirements.txt
```

### Bước 4. Cấu hình biến môi trường

Tạo file `.env` trong thư mục dự án:

```env
DATABASE_URL=your_postgresql_connection_string
DB_SCHEMA=da4
TMDB_API_KEY=your_tmdb_api_key
```

Thay các giá trị mẫu bằng thông tin cấu hình thực tế.

### Bước 5. Chuẩn bị cơ sở dữ liệu

Cấu hình PostgreSQL và thực hiện các bước khởi tạo, nạp dữ liệu theo các tệp SQL và Python của dự án.

### Bước 6. Khởi chạy ứng dụng

```bash
python -m uvicorn main:app --reload
```

Truy cập website:

```text
http://127.0.0.1:8000
```

Tài liệu API:

```text
http://127.0.0.1:8000/docs
```

## 7. Một số API chính

| API | Chức năng |
|---|---|
| `/` | Trang giao diện chính |
| `/me` | Thông tin phiên người dùng |
| `/search` | Tìm kiếm phim |
| `/suggest` | Gợi ý khi nhập từ khóa |
| `/similar/{id}` | Tìm phim tương tự |
| `/likes` | Danh sách phim yêu thích |
| `/history` | Lịch sử hoạt động |
| `/rate/{id}` | Đánh giá phim |
| `/logout` | Đăng xuất |

## 8. Triển khai trực tuyến

Dự án sử dụng Render để triển khai ứng dụng FastAPI.

Cấu hình cơ bản:

**Build Command**

```bash
pip install -r requirements.txt
```

**Start Command**

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

Cần cấu hình các biến môi trường và kết nối PostgreSQL phù hợp trên môi trường triển khai.

## 9. Nhóm thực hiện

**Đồ án:** DA4 – MovieMatch

**Repository:** https://github.com/00000-dev/DA4-MOVIE-

