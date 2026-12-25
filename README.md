# MailDesk

MailDesk hỗ trợ đăng ký từng tài khoản Gmail cá nhân trên Windows 10/11 x64. Ứng dụng có thể sinh địa chỉ dự kiến, tạo mật khẩu, điền biểu mẫu và lưu kết quả do bạn xác nhận. MailDesk chạy trên máy, không cần máy chủ, Docker hay Microsoft Excel.

## Bắt đầu

**Bản chạy sẵn.** Mở `MailDesk.exe` ngay trong thư mục gốc. Bản phát hành chưa có chữ ký số. Hãy kiểm tra nguồn và mã SHA-256 trong `KIEM_THU.md` trước khi chạy. Bạn không cần cài Python khi dùng EXE.

**Chạy từ mã nguồn.** Giải nén toàn bộ ZIP, cài Python 3.12 x64 kèm Tcl/Tk, pip và Python Launcher hoặc thêm Python vào PATH. Mở thư mục chứa `main.py` rồi nhấp đúp `run.cmd`. Lần đầu cần mạng để cài các gói trong `.venv`. Những lần sau có thể làm việc ngoại tuyến. Chỉ thao tác đăng ký cần Internet.

**Lối tắt trên Windows.** Chạy `.\create-shortcuts.ps1` trong PowerShell tại thư mục dự án. Tạo lại lối tắt sau khi tải dự án hoặc di chuyển thư mục vì mỗi lối tắt lưu đường dẫn trên máy.

- `MailDesk.lnk` mở `MailDesk.exe` ở thư mục gốc.
- `MailDesk - Python.lnk` mở `main.py` bằng Python trong `.venv`. Để tạo lối tắt này, chạy `setup.cmd` trước khi chạy script tạo lối tắt. Nếu Windows chặn EXE chưa ký và cho phép chạy mã nguồn, bạn có thể dùng lối tắt này hoặc mở `run.cmd`.

## Tạo Gmail có hỗ trợ điền biểu mẫu

1. Cài Chrome hoặc Edge. Nhập **Họ tên** theo thứ tự Việt Nam (từ cuối là tên) hoặc để trống để tự điền trên Google. Để trống **Tên Gmail** nếu muốn tự sinh tên. Bấm **Gợi ý** để thử tên khác.
2. Chọn **Tạo Gmail** và kiểm tra địa chỉ. Có thể nhập ngày sinh và giới tính để dùng trong phiên này. MailDesk không ghi hai thông tin này vào sổ. Chọn **Tự điền** để mở Chrome hoặc Edge riêng bằng Playwright, hoặc **Mở thủ công** để tự nhập trên [trang đăng ký chính thức](https://accounts.google.com/signup) trong trình duyệt mặc định. Cả hai lựa chọn đều lưu dự kiến và mật khẩu mới trên máy. Bấm **Hủy** để thoát trước khi lưu.
3. Ở các bước nhận diện được, MailDesk điền họ tên, tên Gmail, mật khẩu và ô lặp lại mật khẩu rồi bấm **Tiếp theo** nếu có đúng một nút phù hợp. Mỗi nhóm trường chỉ được điền một lần. Ở trang thông tin cơ bản, hãy kiểm tra ngày sinh và giới tính, hoàn tất những ô còn trống rồi tự bấm **Tiếp theo**. Nếu Google đưa ra danh sách địa chỉ, chọn tạo địa chỉ riêng để hiện ô tên Gmail.
4. Nếu tên bị từ chối, sửa trên trang Google. Nếu giao diện khác hoặc thiếu ô, tiếp tục thủ công. Nút **Sao chép mật khẩu** trong cửa sổ MailDesk giúp điền tay khi cần. Hãy tự thực hiện xác minh và quyết định có đồng ý điều khoản trên Google hay không. Không nhập mã xác minh vào MailDesk.
5. Khi đã vào được hộp thư, ghi nhớ địa chỉ thực tế rồi đóng phiên đăng ký. Bấm **Xác nhận** trong MailDesk để lưu địa chỉ đó. Nếu đã đổi mật khẩu trong lúc đăng ký, cập nhật lại trong **Mật khẩu → Nhập khác**.

**Giới hạn.** Cửa sổ riêng dùng phiên tạm. Đóng phiên sẽ đóng trình duyệt này. Dòng dự kiến vẫn còn kể cả khi mạng lỗi, Google chặn trình duyệt hoặc bạn hủy giữa chừng. MailDesk không tự xác nhận tài khoản. Nếu trình duyệt không mở được, dùng quy trình thủ công bên dưới với dòng đã lưu.

### Khi Google từ chối hoặc một trường còn trống

- **“Rất tiếc, chúng tôi không thể tạo Tài khoản Google cho bạn”** là thông báo chung. MailDesk dừng tự điền khi nhận diện được thông báo, giữ nguyên dòng dự kiến và không gửi lại yêu cầu. Sau khi đóng phiên, bạn có thể mở [hướng dẫn tạo tài khoản của Google](https://support.google.com/accounts/answer/27441?hl=vi).
- **Nếu đăng ký thủ công cũng bị từ chối**, hãy dừng thử lại. MailDesk không đọc nội dung trang ở chế độ thủ công. Bạn có thể dùng mục **Đăng lên cộng đồng trợ giúp** cuối trang hướng dẫn của Google. Chỉ nêu thông báo và bước gặp lỗi, tránh chia sẻ địa chỉ, ngày sinh, số điện thoại, mật khẩu hay mã xác minh.
- **Ô không được điền** có thể do trang đang tải, kiểu ô không được hỗ trợ hoặc đã có dữ liệu. Nếu cần mở lại biểu mẫu, chọn dòng dự kiến có mật khẩu và bấm **Tự điền** cạnh **Kho lưu trữ**. Đây là phiên đăng ký mới dùng cùng dòng và mật khẩu đã lưu. Không dùng lại mật khẩu của tài khoản khác.
- **Tên đã được sử dụng** cần chọn tên khác trên trang Google. MailDesk chỉ kiểm tra trùng với sổ trên máy. Với lỗi số điện thoại, làm theo [hướng dẫn xác minh của Google](https://support.google.com/accounts/answer/114129?hl=vi).

## Đăng ký thủ công

1. Nhập **Họ tên** rồi bấm **Gợi ý**, hoặc điền thẳng **Tên Gmail**. Có thể sửa gợi ý, nhập tên ngắn không kèm miền hoặc địa chỉ đầy đủ. Họ tên là tùy chọn.
2. Bấm **Thêm dự kiến**. Trên Windows, MailDesk sinh mật khẩu riêng gồm 20 ký tự ngẫu nhiên cho mỗi dòng mới, gồm cả chữ hoa, chữ thường, số và ký tự đặc biệt. Tên hợp lệ trong sổ vẫn có thể bị Google từ chối.
3. Chọn một dòng, bấm **Sao chép** nếu cần rồi bấm **Mở đăng ký Google**. Trình duyệt mặc định mở [trang đăng ký chính thức](https://accounts.google.com/signup). Bạn tự điền và xác minh. Mở hay đóng trình duyệt đều giữ nguyên trạng thái trong sổ.
4. Dùng **Trạng thái** để chọn *Dự kiến*, *Chờ xác minh* hoặc *Chưa thành công*. Khi đã vào được hộp thư, bấm **Xác nhận**, nhập Gmail thực tế và bấm **OK** để tự xác nhận. Hủy sẽ giữ nguyên dòng. MailDesk không đọc hộp thư và không xác minh độc lập.
5. Chọn phạm vi trên thanh đầu trang. Nút **Xuất Excel** cho biết số dòng sẽ xuất. Chọn vị trí lưu và xác nhận nếu muốn thay tệp cũ.

### Xem tài khoản và mật khẩu

- Chọn dòng trong danh sách chính, bấm **Mật khẩu** rồi **Hiện**. Hộp thoại hiển thị địa chỉ thực tế nếu đã xác nhận, hoặc địa chỉ dự kiến nếu chưa xác nhận. Mật khẩu tự ẩn sau 15 giây. Trong bảng, các dấu chấm chỉ báo đã lưu mật khẩu.
- Khi đăng ký, dùng mật khẩu này ở trang Google nếu muốn lưu cùng một mật khẩu ở hai nơi. Nút **Sao chép** trong hộp thoại sao chép mật khẩu, còn nút trên danh sách sao chép địa chỉ. MailDesk thử xóa mật khẩu khỏi clipboard sau 30 giây hoặc khi thoát nếu nội dung chưa thay đổi. Lịch sử clipboard và các ứng dụng khác vẫn có thể giữ bản sao.
- **Tạo mới** sinh mật khẩu khác. **Nhập khác** cho phép nhập mật khẩu bạn đã dùng. Chọn **Lưu trên máy** để thay bản đã lưu hoặc **Đóng** để bỏ thay đổi. **Xóa** chỉ xóa mật khẩu trong sổ sau khi xác nhận. Các thao tác này không thay đổi thông tin tại Google.
- Sửa địa chỉ dự kiến, xác nhận một địa chỉ khác và lưu trữ đều giữ mật khẩu của dòng. Khôi phục dòng đã lưu trữ trước khi xem lại. Nếu đã đặt mật khẩu khác tại Google, hãy cập nhật bằng **Nhập khác**. MailDesk không đọc mật khẩu từ Google.
- Dòng cũ hiển thị **Chưa lưu**. Chọn **Mật khẩu** để nhập hoặc tạo rồi lưu. Dòng mới nhập từ Excel cũng được sinh mật khẩu khi ghi vào sổ. Nhập lại tệp không thay mật khẩu của dòng trùng. Excel không nhập hoặc xuất mật khẩu.

### Sửa, lưu trữ và tìm kiếm

- **Sửa** đưa họ tên và địa chỉ dự kiến của dòng chưa xác nhận lên thanh nhập. Chọn **Lưu** hoặc **Hủy**. Khi xác nhận địa chỉ khác, tên dự kiến vẫn còn ở cột riêng. **Sao chép** ưu tiên địa chỉ thực tế nếu đã xác nhận.
- **Đặt lại** cần sự đồng ý của bạn. Sổ xóa địa chỉ thực tế, mật khẩu đã lưu và thời điểm xác nhận, đưa dòng về dự kiến và loại dòng khỏi những lần xuất sau. Báo cáo đã xuất vẫn giữ nội dung cũ.
- **Lưu trữ** loại dòng khỏi danh sách chính và báo cáo. Vào **Kho lưu trữ**, chọn dòng rồi bấm **Khôi phục** để đưa trở lại. Dòng đã lưu trữ vẫn tham gia kiểm tra trùng. Các thao tác này chỉ ảnh hưởng sổ trên máy.
- **Xóa dòng** hoặc phím **Delete** trong bảng sẽ hỏi xác nhận trước khi xóa hẳn dòng, mật khẩu và lịch sử khỏi sổ. Thao tác áp dụng cả trong kho lưu trữ. Không thể hoàn tác trong ứng dụng. Tài khoản Google, bản sao lưu và báo cáo Excel đã xuất vẫn giữ nguyên.
- Tìm theo họ tên có hoặc không dấu, Gmail dự kiến, Gmail thực tế hay mã dòng. Các nút trạng thái hiển thị số lượng trong kết quả tìm kiếm của danh sách đang mở. Bấm một nút để lọc thêm. **Xóa lọc** trả về toàn bộ danh sách hiện tại.
- Mỗi trang tối đa 120 dòng. Kéo đường phân cách tiêu đề để đổi độ rộng cột. Bấm đúp hoặc **Chi tiết** để xem đầy đủ, gồm thời gian tạo, cập nhật, xác nhận và lịch sử. Ứng dụng lưu bộ lọc, danh sách đang mở và dòng đang chọn khi bạn đóng cửa sổ bình thường.
- Tên Gmail dùng chữ a–z, số và dấu chấm, tối thiểu 6 chữ hoặc số, tối đa 30 ký tự kể cả dấu chấm. Không chấp nhận dấu cộng, dấu chấm đầu/cuối, hai dấu chấm liền nhau hoặc miền khác. Khóa so trùng bỏ qua chữ hoa và dấu chấm ở phần tên, áp dụng cho cả hai cột địa chỉ.

| Phím | Thao tác |
| --- | --- |
| Tab / Shift+Tab | Di chuyển giữa các ô và nút |
| Enter | Gợi ý tại ô họ tên, lưu tại ô Gmail, chọn dòng đầu khi tìm kiếm, mở chi tiết trong bảng |
| Ctrl+N | Thoát chế độ sửa, xóa nội dung đang gõ và chuẩn bị thêm dòng |
| Ctrl+F / Esc tại ô tìm | Tìm kiếm / xóa bộ lọc |
| Ctrl+C / F2 trong bảng | Sao chép / sửa dự kiến |
| Ctrl+E / F5 | Xuất theo phạm vi đang chọn / đọc lại danh sách |

## Excel

### Nhập dự kiến

Bấm **Tải mẫu** để tạo sổ trống có một trang tính. Giữ nguyên dòng đầu và thứ tự hai cột. Dùng văn bản thuần, không dán dữ liệu đăng nhập.

| Cột | Nội dung |
| --- | --- |
| `HoTen` | Tùy chọn. Tối đa 100 ký tự, bắt đầu bằng chữ, có thể có khoảng trắng, dấu nối hoặc dấu nháy đơn. |
| `EmailDuKien` | Tên hoặc địa chỉ Gmail. Để trống để lấy gợi ý từ họ tên. Tên chỉ gồm chữ số cần định dạng ô là văn bản. |

- Chọn **Nhập Excel** để xem dòng gốc, địa chỉ sau chuẩn hóa và lý do trùng hoặc lỗi. Dòng trống được bỏ qua. Dòng lỗi ẩn dữ liệu đầu vào. Trang xem trước chứa tối đa 150 dòng để chuyển trang nhanh.
- Chỉ khi bấm **Nhập … dòng**, các dòng hợp lệ mới được ghi trong một giao dịch ở trạng thái *Dự kiến*. Sổ kiểm tra trùng lần nữa khi ghi. Nhập lại cùng địa chỉ sẽ không tạo dòng mới.
- Mỗi tệp `.xlsx` tối đa 5 MiB, 24 MiB sau giải nén, 150 thành phần và 10.000 dòng dữ liệu, không tính tiêu đề. Một trang tính hiển thị, không có ô bên ngoài cột A và B. Không hỗ trợ tệp có mật khẩu, macro, công thức, tên đã định nghĩa, ô lỗi, liên kết ngoài, cột bổ sung hay đối tượng nhúng. Với tệp bị từ chối, chép **chỉ giá trị** vào mẫu mới và gỡ siêu liên kết.
- Một số vi phạm cấu trúc khiến cả tệp bị từ chối. Lỗi họ tên hoặc cú pháp Gmail được tách riêng theo dòng trong bản xem trước.

### Xuất kết quả

- Mặc định **Tất cả đã xác nhận** xuất mọi dòng đã xác nhận chưa lưu trữ, bất kể trang và bộ lọc. **Theo bộ lọc** chỉ xuất phần đã xác nhận trong kết quả hiện tại, tính trên mọi trang. Kho lưu trữ không thuộc phạm vi xuất.
- Trang **Đã xác nhận** chỉ có STT, Gmail thực tế, thời điểm xác nhận UTC và trạng thái. Trang **Tổng hợp** đếm đúng các dòng trong báo cáo. Dữ liệu trên giao diện hiển thị theo giờ máy. Báo cáo không dùng công thức.
- Phạm vi rỗng sẽ không tạo tệp. MailDesk ghi vào tệp tạm cùng thư mục rồi mới thay thế tệp đích. Khi gặp lỗi, đóng bảng tính đang mở, kiểm tra dung lượng và quyền ghi hoặc lưu sang tên khác. Hãy chờ thanh tiến trình đóng trước khi thoát.

## Dữ liệu, sao lưu và khôi phục

Dữ liệu chính nằm tại `%LOCALAPPDATA%\MailDesk\accounts.sqlite3`. MailDesk mã hóa từng mật khẩu trước khi ghi bằng [DPAPI của Windows](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata). Việc giải mã thường cần đúng tài khoản Windows trên cùng máy. Người sử dụng phiên Windows đang mở có thể bấm xem mật khẩu. Hãy khóa màn hình khi rời máy và giữ bản sao riêng trong trình quản lý mật khẩu trước khi đổi máy hoặc cài lại Windows.

Họ tên, địa chỉ, lịch sử và nội dung báo cáo Excel vẫn ở dạng đọc được. Hạn chế quyền truy cập vào dữ liệu và các bản sao. Chỉ nhập mật khẩu trong hộp thoại **Tài khoản và mật khẩu**. Không nhập mã OTP, mã khôi phục, cookie hay token vào MailDesk.

1. **Sao lưu** bằng cách đóng mọi cửa sổ MailDesk rồi sao chép cả thư mục dữ liệu sang nơi riêng. Không sao chép một tệp SQLite đang ghi.
2. **Khôi phục** bằng cách đóng ứng dụng, đổi tên thư mục hiện tại để dự phòng, tạo lại thư mục `MailDesk` và chép bản sao nhất quán vào đó. Tệp chính phải mang tên `accounts.sqlite3`. Không trộn tệp nhật ký giữa hai bản sao. Mở lại ứng dụng và kiểm tra số lượng, trạng thái cùng một vài dòng.
3. **Nâng cấp từ bản khởi tạo hoặc bản v1** sẽ tạo bản sao SQLite `accounts-before-v2-*.sqlite3` trước khi chuyển đổi. Có thể dùng bản này để khôi phục bằng cách chép sang thư mục sạch và đổi tên thành `accounts.sqlite3`. Khởi chạy bản mới sẽ nâng cấp lại.

Schema dùng `PRAGMA user_version=2`. Với dòng cũ đã xác nhận, bản khởi tạo từng ghi đè tên dự kiến. MailDesk giữ địa chỉ thực tế, để trống tên dự kiến đã mất và ghi một sự kiện nâng cấp. Nếu đặt lại dòng đó, hãy dùng **Sửa** để nhập dự kiến mới. Với dòng cũ chưa xác nhận, MailDesk giữ địa chỉ hiện có ở cột dự kiến. Không tái tạo các mốc lịch sử mà bản cũ không lưu.

## Kiểm thử và đóng gói trên Windows

Mở PowerShell trong thư mục mã nguồn có quyền ghi. Chạy lần lượt, đóng cửa sổ ứng dụng trước khi tiếp tục đóng gói.

```powershell
.\setup.cmd
$env:MAILDESK_TEST_BROWSER = "1"  # Kiểm tra thêm biểu mẫu giả lập trong Chrome hoặc Edge
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\run.cmd
.\build.cmd
Get-FileHash .\dist\MailDesk.exe -Algorithm SHA256
```

`setup.cmd` kiểm tra Python 3.12 x64 và Tcl/Tk. `run.cmd` tái sử dụng môi trường cục bộ. `build.cmd` cài các phiên bản đã chốt, kiểm tra phụ thuộc, chạy test và gọi PyInstaller cho tệp GUI độc lập `dist\MailDesk.exe`. Cần mạng để cài các gói chưa có trong bộ nhớ đệm. Nếu gặp lỗi, dừng ở lệnh tương ứng và đọc thông báo.

| Hiện tượng | Cách xử lý |
| --- | --- |
| Không tìm thấy Python hoặc thiếu Tk | Cài bản 3.12 x64 có Tcl/Tk và pip. Kiểm tra `py -3.12-64 -m tkinter`. Nếu dùng PATH, thử `python -m tkinter`. |
| Môi trường cũ sai phiên bản hoặc dự án đã di chuyển | Đổi tên `.venv` rồi chạy lại `setup.cmd`. |
| Không mở được dữ liệu | Đóng các bản MailDesk khác, kiểm tra quyền ghi và dung lượng, sao lưu thư mục trước khi khôi phục. Không hạ phiên bản trên dữ liệu mới. |
| Sổ hiển thị dữ liệu cũ | Bấm F5 để đọc lại SQLite. Đóng cửa sổ khác đang sửa cùng dòng. |
| Không mở được trang đăng ký | Kiểm tra Internet và trình duyệt mặc định, sau đó mở trang đăng ký chính thức. |
| Không xuất được báo cáo | Kiểm tra phạm vi, số lượng xác nhận, quyền ghi, tệp đang mở và phần mở rộng `.xlsx`. |
| Không ghi được EXE khi build | Đóng EXE cũ và kiểm tra quyền ghi vào thư mục dự án. |

### Cấu trúc

| Tệp | Vai trò |
| --- | --- |
| `main.py` | Khởi động, DPI và xử lý lỗi giao diện |
| `maildesk/domain.py` | Chuẩn hóa tên, địa chỉ, thời gian và trạng thái |
| `maildesk/signup.py` | Hỗ trợ điền từng biểu mẫu đăng ký trong Chrome hoặc Edge |
| `maildesk/vault.py`, `maildesk/password_dialog.py` | Sinh, mã hóa và quản lý mật khẩu trên Windows |
| `maildesk/store.py` | SQLite, nâng cấp, sao lưu, lịch sử, bộ lọc và giao dịch |
| `maildesk/importer.py` | Kiểm tra tệp, xem trước và nhập Excel |
| `maildesk/report.py` | Mẫu, báo cáo và thay tệp an toàn |
| `maildesk/ui.py`, `maildesk/widgets.py` | Giao diện, hộp thoại, phân trang và tác vụ nền |
| `tests/` | Dữ liệu giả trong thư mục tạm, mock trình duyệt, kiểm thử SQLite, Excel và Tk |
| `requirements.txt`, `requirements-build.txt` | Phụ thuộc chạy và đóng gói |
| `PROMPT_CODEX.md` | Đặc tả gốc của dự án |

Xem `KIEM_THU.md` để biết môi trường kiểm tra, kết quả thực tế và những bước còn cần xác nhận trên Windows.
