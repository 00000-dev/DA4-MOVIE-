# MovieMatch | DA4
Cài Python 3.12 kèm Python Launcher và VS Code trên Windows. Giải nén, mở thư mục DA4 có start.cmd bằng File > Open Folder. Nhấn Ctrl+Shift+B hoặc mở Terminal > New Terminal và chạy .\start.cmd. Cần Internet lần đầu. Mở http://127.0.0.1:8000 khi Uvicorn sẵn sàng. Dừng bằng Ctrl+C.
Nếu tải tự động thất bại, tải https://files.grouplens.org/datasets/movielens/ml-latest-small.zip vào DA4 với tên ml.zip rồi chạy lại. Xem README.txt trong ZIP để biết điều kiện sử dụng MovieLens của GroupLens.
## Demo
Vào chế độ Khách, tìm Toy Story, chọn Gợi ý phim dưới bản 1995. Khách không thể lưu phim. Thoát, đăng ký tài khoản thử nghiệm, lưu một phim và mở Phim đã lưu. Phiên hết hạn sau 2 giờ hoặc khi tắt máy chủ.
## Mô hình
train.py tạo model.json từ điểm đánh giá thô, ô thiếu bằng 0. Giữ phim có ít nhất 10 đánh giá, chuẩn hóa L2 từng hàng phim, nhân với ma trận chuyển vị để lấy cosine. Loại chính phim đó và giữ tối đa 20 điểm dương cao nhất. Cosine đo độ tương đồng, không phải xác suất thích phim. Huấn luyện lại khi đã dừng máy chủ bằng .\.venv\Scripts\python.exe train.py.
Bản thử nghiệm cục bộ dùng SQLite accounts.db và phiên trong bộ nhớ. Không dùng mật khẩu thật. Chưa cấu hình triển khai công khai. API tại /docs.
