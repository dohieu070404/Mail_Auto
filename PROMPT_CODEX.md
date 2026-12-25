# Hoàn thiện MailDesk trên Windows

Bạn là lập trình viên desktop phụ trách hoàn thiện MailDesk. Hãy mở workspace hiện tại trong VS Code, đọc mã nguồn, sửa trực tiếp, chạy kiểm thử và tạo bản phát hành có thể dùng được. Làm đến khi các tiêu chí nghiệm thu bên dưới được đáp ứng trong phạm vi môi trường cho phép. Trả lời và viết tài liệu bằng tiếng Việt. Không dừng sau phần phân tích hay chỉ đưa mã mẫu vào chat.

## 1. Mục tiêu và ranh giới

Xây dựng ứng dụng Windows 10/11 x64 hỗ trợ người dùng tự đăng ký Gmail cá nhân có đuôi @gmail.com và quản lý kết quả trong Excel. Tự động hóa phần chuẩn bị danh sách, kiểm tra trùng cục bộ, lưu tiến trình, thống kê và xuất báo cáo. Người dùng trực tiếp đăng ký và xác minh trên trang chính thức của Google.

- Phân biệt rõ địa chỉ dự kiến với email đã được người dùng xác nhận. Không khẳng định Google đã kiểm tra tính khả dụng hoặc xác thực hộp thư.
- Chỉ mở https://accounts.google.com/signup trong trình duyệt mặc định khi người dùng chủ động bấm cho một dòng. Không tự động điền, gửi biểu mẫu, điều khiển trình duyệt, đọc phiên đăng nhập, vượt CAPTCHA, OTP hoặc QR. Không mở nhiều tab theo danh sách.
- Không nhập, lưu, ghi log hay xuất mật khẩu, mã xác minh, cookie, token hoặc thông tin khôi phục. Khuyến nghị dùng trình quản lý mật khẩu trong trình duyệt. Không tích hợp dịch vụ nhận OTP, proxy hay công cụ né xác minh.
- Giữ đúng phạm vi Gmail cá nhân. Không đổi thành email tạm, alias hoặc tài khoản Google Workspace. Không tạo tài khoản thật khi phát triển hay kiểm thử.

## 2. Khảo sát dự án trước khi sửa

1. Xác định thư mục gốc chứa main.py, maildesk/, tests/ và README.md. Kiểm tra git status nếu đã dùng Git, giữ nguyên các thay đổi của người dùng. Bỏ qua .venv, build, dist và dữ liệu riêng.
2. Đọc main.py, maildesk/store.py, maildesk/ui.py, maildesk/report.py, tests/test_app.py và các script .cmd. Chạy bộ test hiện có trước khi thay đổi. Lập danh sách phần đã có và phần cần làm, sau đó triển khai ngay.
3. Duy trì Python 3.12, Tkinter/ttk, SQLite, openpyxl, unittest và PyInstaller. Ưu tiên tách giao diện, nghiệp vụ, truy cập SQLite và xử lý Excel. Mỗi thao tác phải có kết quả thật, không dùng nút giả hoặc số liệu cố định. Không yêu cầu cài Microsoft Excel, Docker hoặc chạy server.
4. Dùng thư mục dữ liệu thử nghiệm tạm. Không xóa hoặc thử migration trực tiếp trên dữ liệu cá nhân. Nếu thay đổi schema, thực hiện migration có phiên bản bằng PRAGMA user_version, giao dịch, bản sao lưu SQLite nhất quán và kiểm thử nâng cấp từ bản khởi tạo.

## 3. Hoàn thiện luồng nghiệp vụ

### Quản lý địa chỉ

- Cho nhập tên Gmail hoặc địa chỉ đầy đủ. Hỗ trợ gợi ý từ họ tên tiếng Việt, loại dấu, chuyển đ thành d. Cho phép sửa tên trước khi lưu và sao chép địa chỉ của dòng đang chọn.
- Tách riêng giá trị hiển thị và khóa so trùng cục bộ. Với Gmail cá nhân, không phân biệt hoa thường và dấu chấm khi so trùng. Chặn sai tên miền, ký tự lạ, dấu chấm đầu/cuối, hai dấu chấm liên tiếp và dấu cộng. Thông báo cụ thể lỗi từng trường. Không gửi truy vấn kiểm tra tồn tại hàng loạt.
- Lưu địa chỉ đề xuất ban đầu và địa chỉ thực tế riêng để xử lý trường hợp tên đã bị sử dụng. Khi nâng cấp dữ liệu cũ, không tự suy diễn tên đề xuất đã mất. Kiểm tra trùng cả hai trường trong cùng giao dịch, không ghi đè dòng khác.
- Mỗi dòng có mã cố định, thời gian tạo bản ghi, thời gian cập nhật, trạng thái, thời điểm xác nhận thủ công. Ghi UTC, hiển thị giờ máy và ghi rõ múi giờ trong báo cáo.
- Giữ bốn trạng thái Dự kiến, Chờ xác minh, Đã xác nhận, Chưa thành công. Cho người dùng tự đổi giữa các trạng thái chưa xác nhận. Bấm mở Google, đóng trình duyệt, hết thời gian hoặc nhập tệp đều không được tự chuyển thành Đã xác nhận.
- Chỉ chuyển thành Đã xác nhận sau khi người dùng nhập địa chỉ thực tế và xác nhận đã vào được Gmail. Hủy hộp thoại phải giữ nguyên dữ liệu. Nếu đặt lại một dòng đã xác nhận, yêu cầu đồng ý, bỏ thời điểm xác nhận hiện tại và loại khỏi lần xuất kế tiếp. Ghi lịch sử đổi trạng thái trong cùng giao dịch.
- Cho sửa dự kiến, lưu trữ và khôi phục dòng. Giải thích rõ các thao tác chỉ tác động đến dữ liệu trên máy. Sau khi khởi động lại, khôi phục bộ lọc và mục làm việc gần nhất nếu còn hợp lệ.

### Excel

- Thêm nút tải mẫu .xlsx trống với các cột HoTen, EmailDuKien. Hỗ trợ nhập tệp .xlsx vào vùng xem trước, hiển thị số dòng hợp lệ, trùng và lỗi kèm số dòng gốc. Chỉ ghi những dòng hợp lệ khi người dùng đồng ý. Mọi dòng nhập đều ở trạng thái Dự kiến. Nhập lại cùng tệp không tạo bản ghi trùng.
- Từ chối macro, công thức, ô lỗi và cột nhạy cảm. Giới hạn kích thước tệp và số dòng hợp lý, ghi rõ trong README. Không thực thi nội dung từ tệp. Ghi dữ liệu văn bản vào Excel dưới dạng chuỗi để ngăn chèn công thức.
- Giữ nút Xuất Excel mặc định chỉ xuất các địa chỉ thực tế đang được xác nhận và chưa lưu trữ. Hiện số lượng và phạm vi trước khi xuất. Cho chọn xuất toàn bộ địa chỉ đã xác nhận hoặc phần đã xác nhận trong bộ lọc. Tuyệt đối không lẫn địa chỉ dự kiến, chờ hay thất bại.
- Các cột gồm STT, Địa chỉ Gmail, Thời điểm xác nhận, Trạng thái. Đặt tiêu đề tiếng Việt, bộ lọc, cố định hàng đầu, chỉnh độ rộng và kiểu ngày giờ. Thêm trang Tổng hợp chỉ chứa số liệu theo phạm vi xuất. Nếu không có dữ liệu, báo rõ và không tạo tệp rỗng.
- Ghi ra tệp tạm trong thư mục đích, thay thế an toàn sau khi ghi thành công. Xác nhận trước khi ghi đè. Nếu tệp bị khóa, thư mục thiếu quyền hoặc người dùng hủy, giữ nguyên tệp cũ và hướng dẫn xử lý.

## 4. Giao diện và chất lượng

- Thiết kế giao diện tiếng Việt dễ đọc trên Windows. Giữ bảng danh sách là phần chính, thanh tìm kiếm và lọc phía trên, hành động theo dòng ở dưới, số liệu thực theo trạng thái. Làm rõ nhãn Họ tên và Tên Gmail. Tránh thông báo dài bị cắt, màu chữ khó đọc và thao tác thừa.
- Tối ưu cửa sổ ở 1366×768, 1920×1080 và tỷ lệ hiển thị 100–150%. Cho phép đổi kích thước. Kiểm tra thứ tự Tab, phím Enter, Ctrl+F tìm kiếm và Ctrl+E xuất Excel. Có hướng dẫn khi danh sách rỗng và thông báo khi không có kết quả tìm kiếm.
- Tác vụ Excel dài chạy ngoài luồng giao diện. Dùng kết nối SQLite riêng trên từng luồng hoặc chuyển dữ liệu sang cấu trúc độc lập. Cập nhật Tkinter qua hàng đợi và after trên luồng chính. Chặn bấm trùng, hiển thị tiến độ và giải phóng tài nguyên đúng cách.
- Chỉ lưu dữ liệu ứng dụng trong %LOCALAPPDATA%\MailDesk. Cho chọn nơi lưu báo cáo. Không ghi địa chỉ đầy đủ vào log chẩn đoán, không gửi telemetry. Thông báo rõ dữ liệu SQLite và Excel chứa thông tin cá nhân, không tuyên bố đã mã hóa nếu chưa triển khai.
- Đảm bảo run.cmd, setup.cmd, build.cmd hoạt động từ đường dẫn có dấu và khoảng trắng. Kiểm tra phiên bản Python, dùng .venv và chốt phiên bản phụ thuộc đã kiểm thử. Sau lần cài đầu, app chạy được offline trừ thao tác truy cập Google.

## 5. Nghiệm thu và bàn giao

Viết và chạy test bằng dữ liệu giả, mock trình duyệt và hộp thoại. Không làm yếu kiểm thử sẵn có. Bổ sung tối thiểu các tình huống sau.

1. Tạo gợi ý từ họ tên tiếng Việt, so trùng dấu chấm và chữ hoa, từ chối địa chỉ sai hoặc dữ liệu giống công thức.
2. Thêm, sửa, tìm, lọc, lưu trữ, khôi phục, khởi động lại và nâng cấp database cũ. Lỗi giữa giao dịch phải rollback.
3. Mở Google không thay đổi trạng thái. Xác nhận tên khác dự kiến, hủy xác nhận và xử lý trùng với một dòng khác.
4. Nhập tệp lẫn dòng trùng, dòng hỏng và dòng đúng. Kiểm tra nhập lại, hủy nhập, công thức và tệp không hợp lệ.
5. Tạo bốn dòng thuộc bốn trạng thái. Xuất Excel, mở lại bằng openpyxl và kiểm tra chỉ có đúng một địa chỉ đã xác nhận. Kiểm tra bộ lọc, tệp bị khóa, hủy lưu và dữ liệu trống.
6. Chạy thử giao diện với 1.000 dòng giả. Ghi rõ các phép thử đã chạy, bị bỏ qua hoặc còn cần Windows.

Trên Windows dùng các lệnh sau trong PowerShell tại thư mục gốc.

```powershell
.\setup.cmd
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\run.cmd
.\build.cmd
```

Kiểm tra dist\MailDesk.exe trên Windows bằng hồ sơ thử nghiệm, mở ứng dụng, lưu một dòng, đóng mở lại và xuất Excel. Nếu môi trường không phải Windows, vẫn triển khai mã và chạy mọi bài kiểm thử khả dụng, ghi rõ phần chưa thể kiểm tra. Không báo đã tạo EXE khi chưa có tệp thật.

Cập nhật README.md bằng tiếng Việt với hướng dẫn dùng, cách sao lưu và khôi phục, giới hạn, xử lý lỗi và cách đóng gói. Tạo ZIP mã nguồn sạch, loại trừ .venv, .git, cache, build, dist, file dữ liệu và bí mật. Chỉ giao riêng EXE nếu đã build thành công. Cuối cùng tóm tắt file đã sửa, tính năng đã hoàn thành, kết quả kiểm thử có số liệu, đường dẫn sản phẩm và giới hạn còn lại.
