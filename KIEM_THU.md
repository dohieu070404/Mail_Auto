# Biên bản kiểm thử MailDesk

Ngày 25/12/2026. Mọi cơ sở dữ liệu và địa chỉ dùng trong các phép thử đều nằm trong hồ sơ tạm. Trình duyệt được giả lập khi kiểm thử nút đăng ký. Không tạo tài khoản thật hay kết nối đến hộp thư.

## Bản xử lý thông báo từ chối ngày 25/12/2026

**59/59 bài kiểm thử đạt** trong 20,981 giây với `MAILDESK_TEST_BROWSER=1`. Hai tệp `MailDesk.exe` ở thư mục gốc và `dist` giống nhau, mỗi tệp 51.502.895 byte.

SHA-256 của bản hiện tại là `8ee4c48c4ef646730fa4cb2b36fe2af010f10b2838c04a819a07b96728004222`.

- Tái hiện thông báo từ chối dưới tiêu đề “Lỗi” trong trang giả lập. Kiểm tra cả văn bản bị chia giữa nhiều thẻ, khoảng trắng đặc biệt và thông báo ẩn. Khi thấy lỗi, ứng dụng dừng trước khi điền và không bấm Tiếp theo.
- Đóng phiên giữ nguyên dòng dự kiến. Nếu đồng ý, ứng dụng mở hướng dẫn của Google. Nếu từ chối, ứng dụng không mở trang nào. Không thử tạo tài khoản thật.
- Mã biên dịch trong EXE khớp mã nguồn. Kiểm thử giao diện dùng bản Python. Chưa chạy EXE mới vì Windows Application Control chặn các bản trước trên máy này.

## Bản có nút Xóa dòng và tùy chọn tự điền ngày 25/12/2026

**57/57 bài kiểm thử đạt** trong 18,304 giây khi chạy `build.cmd` với `MAILDESK_TEST_BROWSER=1`. Hai bản `MailDesk.exe` trong thư mục gốc và `dist` trùng nhau, mỗi tệp 51.501.242 byte.

SHA-256 của bản này là `7b09ca9c0b961c6a8b4a029284c3545c54523261490be4d31e6b4dc3bd0cd228`.

- Kiểm tra hủy xóa, xóa dòng đang sửa, xóa trong kho, dọn lịch sử và lựa chọn cũ, phát hiện thay đổi đồng thời và hoàn tác khi gặp lỗi SQLite.
- Kiểm tra trường chưa sẵn sàng, ngày sinh, giới tính, cảnh báo xác minh và thông báo từ chối trên các trang giả lập. Chạy riêng luồng Tk đến trình duyệt với lỗi “Không thể tạo tài khoản”. Ứng dụng dừng tự điền, giữ một dòng dự kiến và hỏi trước khi mở thủ công. Lệnh mở trang thủ công được giả lập. Chưa kiểm thử đăng ký thật trên Google.
- Kiểm tra checksum PE x64 và mã biên dịch trong EXE khớp mã nguồn. Windows Application Control vẫn chặn EXE. Kết quả kiểm thử giao diện áp dụng cho bản Python.

## Bản có nút Tạo Gmail ngày 25/12/2026

**50/50 bài kiểm thử đạt** trong 15,032 giây khi chạy `build.cmd` với `MAILDESK_TEST_BROWSER=1`. Hai bản `MailDesk.exe` trong thư mục gốc và `dist` trùng nhau, mỗi tệp 51.495.446 byte.

SHA-256 của bản này là `de748059363725adf175d9a1a9cd9c7f5c3ffa2daa2ec7c84c2f4ca3ba9ac8f9`.

- Kiểm tra giao diện Tk, sinh tên, hủy, trùng địa chỉ và lỗi trình duyệt. Thử biểu mẫu giả lập trong trình duyệt với mọi yêu cầu của trang do bộ kiểm thử xử lý tại chỗ. Kiểm tra không điền ở tên miền khác, không ghi đè dữ liệu đã nhập và không bấm nút đồng ý.
- Chạy riêng luồng từ nút **Tạo Gmail** qua ba màn hình giả lập liên tiếp. Họ tên, tên Gmail và hai ô mật khẩu đều được điền đúng. Kết thúc phiên vẫn giữ trạng thái **Dự kiến**. Chưa kiểm thử trên trang Google thật hay tạo tài khoản thật.
- Đã kiểm tra checksum PE x64, thành phần Playwright và mã biên dịch của `main.py` cùng toàn bộ gói `maildesk`. Windows Application Control chặn EXE. Kết quả kiểm thử giao diện áp dụng cho bản Python.

## Bản trước khi thêm nút Tạo Gmail ngày 25/12/2026

**44/44 bài kiểm thử đạt** trong 11,809 giây khi chạy lại sau khi đóng gói. Hai tệp `MailDesk.exe` ở thư mục gốc và trong `dist` giống nhau, mỗi tệp có dung lượng 14.155.453 byte.

SHA-256 của bản trước là `ea198232da245f09c039db1260abb19bccfca4a2f7084896f496e286e0bfa5a3`.

- Đã kiểm tra checksum PE của tệp GUI x64. Mã đã biên dịch của `main.py` và toàn bộ mô-đun trong `maildesk` khớp mã nguồn.
- Đã tạo và kiểm tra đường dẫn đích, thư mục làm việc và tham số của cả hai lối tắt. Windows Application Control chặn `MailDesk.exe` nên chưa xác nhận được giao diện qua `MailDesk.lnk`.
- Mở `MailDesk - Python.lnk` với thư mục dữ liệu tạm đã tạo cơ sở dữ liệu và hiển thị cửa sổ chính. Cửa sổ phản hồi và đóng bình thường.

## Bản có mật khẩu trên Windows 11 trước lần đóng gói lại ngày 25/12/2026

**44/44 bài đạt** trong 11,173 giây khi chạy `build.cmd` với Python 3.12.10 x64 và Tk 8.6.15. Đã chạy thêm hai phiên `main.py` trên cùng hồ sơ tạm. Sau khi thêm dự kiến, xác nhận bằng địa chỉ khác rồi mở lại, chương trình chọn đúng tài khoản và đọc được đúng mật khẩu ban đầu.

- Mỗi dự kiến mới được cấp một mật khẩu 20 ký tự. Đã thử thêm trực tiếp, nhập nhiều dòng, nhập trùng, sửa, xác nhận, lưu trữ, khôi phục, đặt lại và nâng cấp dữ liệu v1 có sao lưu. Các dòng cũ không bị gán mật khẩu giả.
- Đã kiểm tra mã hóa và giải mã bằng DPAPI, hoàn tác khi mã hóa thất bại, ngăn đọc sai dòng và ngăn lưu đè khi dữ liệu đã thay đổi. Mật khẩu thử không xuất hiện ở dạng rõ trong tệp SQLite, lịch sử hay dữ liệu XML của báo cáo Excel.
- Đã kiểm tra hiện, tự ẩn với thời gian thử rút ngắn, sao chép, xóa clipboard, tạo lại, hủy, thay và xóa mật khẩu. Đã sửa lỗi xóa nhầm địa chỉ vừa sao chép sau mật khẩu.
- Đã sửa và kiểm tra lại hai lỗi ở bản trước gồm lưu sau khi đổi trạng thái trong lúc sửa và mở đăng ký từ dữ liệu cũ. Hai hạn chế về gợi ý tên ngắn và tên dành riêng vẫn còn.
- PyInstaller tạo `dist/MailDesk.exe` có dung lượng 14.155.589 byte. Đã kiểm tra checksum PE và đối chiếu cả tám mô-đun Python trong gói với mã nguồn. Windows Application Control chặn mở EXE, nên kết quả chạy giao diện ở trên áp dụng cho bản mã nguồn. Không thử đăng ký thật tại Google.

SHA-256 của bản có mật khẩu là `d75e0d588102c7dd332dfe771be14671813e1324374b6396a0ef6ffda8afca80`.

## Lịch sử kiểm thử Windows 11 trước khi thêm mật khẩu

**Kết quả chính.** Cả 37 bài kiểm thử có sẵn đều đạt trong 8,504 giây, không bỏ qua bài nào khi chạy bằng `build.cmd` trên Windows 11 x64 (build 26300). Các tình huống bổ sung bên dưới được thử riêng và chưa có trong 37 bài này. Không sửa mã ứng dụng trong đợt kiểm thử này.

### Các vấn đề còn gặp

| Thao tác để tái hiện | Kết quả quan sát | Cách xử lý tạm thời |
| --- | --- | --- |
| Chọn một dự kiến, bấm **Sửa**, nhập tên mới, chuyển sang **Chờ xác minh**, rồi bấm **Lưu**. | Cùng một cửa sổ vẫn báo dòng đã đổi ở cửa sổ khác. F5 rồi lưu lại vẫn lỗi. Trạng thái mới được ghi, tên cũ vẫn còn. Trong `maildesk/ui.py`, hàm `change` làm mới danh sách nhưng `add` vẫn so sánh với thời điểm cập nhật cũ trong `self.editing`. | Lưu tên trước khi đổi trạng thái. Nếu đã gặp lỗi, giữ lại nội dung vừa gõ, bấm **Hủy**, chọn **Sửa** và nhập lại. |
| Mở cùng danh sách ở hai cửa sổ. Xác nhận một dòng ở cửa sổ thứ hai rồi bấm **Mở đăng ký Google** cho dòng đó ở cửa sổ thứ nhất. | Nút vẫn gọi trình duyệt một lần vì `open_signup` đọc bản ghi đã tải trước đó. Đã mô phỏng cửa sổ thứ hai bằng kết nối SQLite độc lập. | Bấm F5 trước khi thao tác ở cửa sổ cũ. Nút đăng ký sẽ bị vô hiệu hóa cho dòng đã xác nhận. |
| Nhập **Lê An**, bấm **Gợi ý** rồi **Thêm dự kiến**. | Gợi ý `lean` chỉ có 4 ký tự, bị từ chối khi lưu. Excel cũng báo lỗi nếu chỉ điền họ tên này. | Sửa gợi ý để có ít nhất 6 chữ hoặc số trước khi lưu hay nhập Excel. |
| Nhập `postmaster` vào sổ trống, xác nhận thủ công rồi xuất. | Sổ cho phép cả ba bước. Excel cũng coi tên này hợp lệ khi nhập vào sổ trống. [Google dành riêng tên Postmaster](https://support.google.com/mail/answer/9211434?hl=vi). | Chọn tên khác. Chỉ bấm **Xác nhận** sau khi đã vào được hộp thư thực tế. |

### Môi trường, khởi chạy và đóng gói

- Ban đầu `setup.cmd` dừng vì thiếu Python 3.12 x64. Sau khi cài Python 3.12.10 cho người dùng hiện tại, `setup.cmd` và `pip check` thành công. Môi trường dùng Tk 8.6.15, SQLite 3.49.1 và openpyxl 3.1.5. Trong môi trường giới hạn, 10 bài Tk bị bỏ qua do không nạp được `init.tcl`. Lần chạy đầy đủ trên Windows đã chạy cả 10 bài này.
- Chạy `run.cmd` từ phiên lệnh đã mở được ứng dụng với hồ sơ tạm. Mở trực tiếp bằng `Start-Process` bị Windows Application Control chặn với thông báo về tệp tải từ Internet. Cả ba tệp CMD có `ZoneId=3`. Không thay đổi chính sách Windows hoặc gỡ nhãn nguồn tệp.
- `build.cmd` đã tạo `dist/MailDesk.exe` bằng PyInstaller 6.16.0. Windows Application Control cũng chặn mở EXE. **Chưa xác nhận chạy EXE trên máy này.** Kiểm tra tĩnh cho thấy tệp GUI x64 có checksum PE hợp lệ, có Python, Tk, SQLite và các thư viện Excel. Mã biên dịch của sáu mô-đun nghiệp vụ và giao diện khớp mã nguồn. Không thấy tệp SQLite hoặc Excel trong gói.
- Bản build Windows có dung lượng 14.136.954 byte và SHA-256 `3931fed9dafdbd78fd08a0824ba4ebf73c3847d020d633c08b7a8797f4d02483`. Bản Wine được ghi riêng bên dưới.

### Các phép thử bổ sung đã đạt

- Giao diện xử lý được trường hợp trình duyệt báo mở thất bại, giữ nguyên trạng thái và hiển thị đường dẫn đăng ký. Địa chỉ sai hoặc trùng bị từ chối khi xác nhận. Địa chỉ trùng với chính dự kiến của cùng dòng được chấp nhận. Đã mở lại giao diện từ mã nguồn và kiểm tra hai dòng xác nhận trong báo cáo.
- Với 36 yêu cầu ghi cùng một địa chỉ theo các cách viết khác nhau trên 6 luồng, SQLite chỉ ghi 1 dòng. Kiểm tra toàn vẹn và khóa ngoại đều đạt.
- Xem trước 10.000 dòng mất 1,251 giây, nhập mất 0,466 giây. Nhập lại không thêm dòng. Sau khi tạo trạng thái xác nhận giả trong cơ sở dữ liệu tạm, xuất mất 2,829 giây. Đọc lại đủ 10.000 địa chỉ đúng thứ tự và đúng tổng số. Thời gian này không bao gồm bước tạo trạng thái giả.
- Khi một tiến trình giữ tệp Excel đang mở trên Windows, ghi đè bị từ chối và nội dung tệp cũ được giữ nguyên. Phép thử dùng tệp mở bằng Python, chưa thử bằng Microsoft Excel.

**Khôi phục lựa chọn.** Bài kiểm thử 1.000 dòng và lần mở lại giao diện bằng Python đều khôi phục đúng dòng. Sau lần thử qua `run.cmd`, hồ sơ tạm ghi nhận dòng 1 thay vì dòng 2. Cả hai bản ghi còn nguyên. Chưa xác định thời điểm đổi lựa chọn và chưa tái hiện được vì Windows chặn lần mở trực tiếp sau đó.

**Giới hạn.** Các thao tác với Google sử dụng trình duyệt giả lập. Chưa kiểm tra việc đăng ký, xác minh, tính khả dụng của tên hay khả năng nhận thư tại Google.

## Lịch sử kiểm thử trên Linux và Wine

### Kiểm thử tự động

Chạy `python -m unittest discover -s tests -v` trong môi trường có Tk và màn hình.

| Giai đoạn | Kết quả |
| --- | --- |
| Mã khởi tạo trên Linux, trước khi có màn hình ảo | 9 đạt, 2 bỏ qua do thiếu màn hình |
| Mã khởi tạo sau khi có màn hình ảo | 11/11 đạt |
| Sau thay đổi dữ liệu và kiểm thử nâng cấp | 20/20 đạt |
| Sau thay đổi Excel | 29/29 đạt |
| Giao diện và nghiệp vụ hoàn chỉnh, Python 3.12.16 trên Linux, Tk 9.0 | 37/37 đạt |
| Python 3.12.10 Windows x64, Tk 8.6, chạy qua Wine 10 trong máy ảo Linux ngoại tuyến | 37/37 đạt, không bỏ qua |

Các bài gốc được giữ nguyên. Đã sửa lỗi in kết quả đo thời gian trên đầu ra CP1252 và cảnh báo Tkinter khi thu hồi hộp thoại cũ ở luồng nền. Lần kiểm tra lại trên Wine không còn hai lỗi này.

- **SQLite** kiểm tra so trùng chéo, thay đổi đồng thời, sửa, tìm, lưu trữ, khôi phục, chuyển trạng thái, khôi phục phiên, bản sao trước nâng cấp và hoàn tác khi phát sinh lỗi giữa giao dịch.
- **Excel** kiểm tra mẫu trống, dòng hỏng/trùng, nhập lại, cột lạ, macro, công thức, ô lỗi, giới hạn, nhóm dữ liệu xuất, định dạng ngày, trang tổng hợp, hủy lưu và lỗi quyền ghi giả lập. Tệp xuất được đọc lại bằng openpyxl.
- **Tk** kiểm tra nhập, sửa, hủy, sao chép, xác nhận, đặt lại, phím tắt, điều hướng Tab, hộp thoại, tác vụ nền, phân trang và khôi phục lựa chọn trong 1.000 dòng.

### Phép thử bổ sung ngoài bộ unittest

| Tình huống | Kết quả quan sát |
| --- | --- |
| Màn hình ảo 1366×768 và 1920×1080, mô phỏng mức 100%, 125%, 150% bằng Tk | Cả 6 trường hợp đều thấy đủ các nút chính, nút trang, vùng nhập và các dòng đầu của bảng. Cửa sổ hẹp có cuộn ngang. |
| 10.000 dòng Excel giả trên Linux | Xem trước 0,456 giây, ghi SQLite 0,137 giây, xuất 0,925 giây. Nhập lại thêm 0 dòng. Mở lại báo cáo thấy 10.000 bản ghi và một hàng tiêu đề. |
| 36 yêu cầu ghi cùng một khóa bằng 6 luồng và kết nối riêng | Chỉ 1 lần ghi thành công. Kiểm tra toàn vẹn và khóa ngoại đều đạt. |
| Tệp chứa liên kết ngoài, khai báo DTD, XML hỏng và nội dung giải nén trên 24 MiB | Từ chối cả 4 tệp trước khi ghi. |
| `setup.cmd` và `run.cmd` trong thư mục có khoảng trắng và dấu tiếng Việt trên Wine | Tạo được môi trường, cài phụ thuộc từ các wheel đã tải và mở ứng dụng. Dữ liệu và dòng đang chọn được giữ lại. |

Thời gian là số đo của môi trường kiểm thử, có thể khác trên máy khác.

### Phạm vi chưa xác nhận ở lần thử trên Wine

Chưa kiểm tra Windows 10/11 cài trực tiếp, Microsoft Excel đang giữ khóa tệp thật, máy nhiều màn hình với DPI khác nhau, bộ gõ tiếng Việt của Windows hoặc cảnh báo tin cậy của Windows. Chưa chạy toàn bộ `build.cmd` trên Windows thật. Bản EXE chưa ký số. Không có kiểm thử đăng ký thật tại Google.

Để kiểm tra tại chỗ, dùng hồ sơ Windows thử nghiệm riêng. Mở EXE, thêm một dự kiến giả, đóng và mở lại, kiểm tra dòng vừa lưu. Xác nhận bằng một địa chỉ giả khác trong hồ sơ thử, xuất ra thư mục tạm và kiểm tra hai trang tính. Mở tệp trong Excel rồi thử ghi đè để kiểm tra thông báo khi tệp bị khóa. Không sử dụng dữ liệu cá nhân trong phép thử.

### Kiểm tra tệp thực thi trên Wine

Đóng gói bằng Python 3.12.10 Windows x64 và PyInstaller 6.16.0 trong Wine. Đã kiểm tra định dạng PE32+ cho kiến trúc x86-64, hệ thống con Windows GUI, checksum PE, thư viện chạy Python, Tk và SQLite. Đã đối chiếu mã bytecode của các mô-đun MailDesk với mã nguồn bàn giao và nội dung các DLL với bộ Python Windows dùng để đóng gói. Không kèm cơ sở dữ liệu, báo cáo Excel hay bộ test trong EXE.

Tệp `MailDesk.exe` có dung lượng 13.304.260 byte. Mã SHA-256 của bản phát hành là

```text
855ed9cbfabf7f7d77cc9ee9532b7fd67ee89c574ecd516fa3b514200037f7ab
```

**Kết quả chạy trực tiếp EXE trên Wine.** Với hồ sơ thử nghiệm trống, đã thêm một dự kiến, xác nhận một địa chỉ giả khác, đóng hẳn và mở lại EXE. Cả hai địa chỉ, trạng thái và lựa chọn đều được khôi phục. Đã dùng Ctrl+E, lưu qua hộp thoại Windows và đóng ứng dụng. Kiểm tra SQLite thấy một bản ghi, hai sự kiện và dữ liệu toàn vẹn. Mở lại báo cáo bằng openpyxl thấy đúng một Gmail thực tế, thời gian UTC dạng ngày giờ và tổng số bằng 1. Hồ sơ thử nghiệm và tệp Excel này không được đưa vào bản phát hành.
