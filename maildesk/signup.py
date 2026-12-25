"""Hỗ trợ điền một biểu mẫu đăng ký Gmail trong cửa sổ riêng."""
from datetime import date, datetime
from urllib.parse import urlsplit

SIGNUP = "https://accounts.google.com/signup"
SIGNUP_HELP = "https://support.google.com/accounts/answer/27441?hl=vi"
MANUAL = "Tiếp tục trong trình duyệt. Bạn tự nhập thông tin cá nhân, xác minh và xem điều khoản."
BLOCKED = ("Google đã từ chối yêu cầu đăng ký. MailDesk đã dừng tự điền. "
           "Đóng phiên để quay lại dòng dự kiến.")
INVALID = "Google báo lỗi trên biểu mẫu. Kiểm tra dòng cảnh báo và sửa trực tiếp trên trang."
VERIFY = "Hãy tự xác minh trên Google. Đừng nhập mã xác minh vào MailDesk."
PROFILE = "Kiểm tra ngày sinh, giới tính trên Google và bấm Tiếp theo."
GENDERS = {
    "Nữ": ["nữ", "female"], "Nam": ["nam", "male"],
    "Không muốn trả lời": ["không muốn trả lời", "không muốn cho biết", "rather not say"],
}
FILLED = {
    "name": "Đã điền họ tên. Nếu trang chưa chuyển, kiểm tra lại rồi bấm Tiếp theo.",
    "username": "Đã điền tên Gmail. Nếu Google báo trùng, hãy chọn tên khác trên trang.",
    "password": "Đã điền mật khẩu. Bạn tự xác minh và xem điều khoản trên trang Google.",
    "profile": PROFILE,
}
ERROR = ("Không mở được phiên điền tự động. Kiểm tra Chrome hoặc Edge và kết nối mạng. "
         "Bạn vẫn có thể chọn dòng đã lưu rồi bấm Mở đăng ký Google.")


def profile_fields(birthday, gender):
    """Chỉ dùng thông tin do người dùng cung cấp trong phiên đăng ký."""
    fields = {}
    if birthday.strip():
        try:
            birth = datetime.strptime(birthday.strip(), "%d/%m/%Y").date()
        except ValueError:
            raise ValueError("Nhập ngày sinh hợp lệ theo dạng ngày/tháng/năm.") from None
        if birth > date.today():
            raise ValueError("Ngày sinh không được ở tương lai.")
        fields.update(day=str(birth.day), month=str(birth.month), year=str(birth.year))
    if gender:
        fields["gender"] = GENDERS[gender]
    return fields


# Chỉ thao tác với biểu mẫu đăng ký trên trang chính. Kiểm tra lại ngay
# trong tài liệu để tránh điền sang trang khác khi trình duyệt chuyển bước.
_FORM = r"""({step, values}) => {
    if (location.origin !== 'https://accounts.google.com' || window !== top) return 'manual';
    const path = location.pathname.split('/');
    const signup = path.includes('signup');
    if (!signup && !path.some(part => /^(error|errorpage)$/i.test(part))) return 'manual';
    // Có trang chỉ đặt chữ "Lỗi" trong h1, còn thông báo nằm ở div/span.
    // Chỉ trả về trạng thái. Không gửi nội dung trang về ứng dụng.
    const text = (document.body?.innerText || '').normalize('NFC').replace(/\s+/g, ' ');
    if (/không thể tạo tài khoản google cho bạn|could(?: not|n['’]t) create your google account/i.test(text))
        return 'blocked';
    if (!signup) return 'manual';
    const visible = e => e && e.getClientRects().length && getComputedStyle(e).visibility === 'visible';
    const find = selector => [...document.querySelectorAll(selector)].find(visible);
    const notices = [...document.querySelectorAll('h1,h2,[role="heading"],[role="alert"],p')]
        .filter(visible).map(e => e.innerText.replace(/\s+/g, ' '));
    const refusals = [
        /couldn.t create (your |a )?(google )?account|couldn.t sign you in|browser or app may not be secure/i,
        /không thể tạo tài khoản|không thể đăng nhập|trình duyệt .*không an toàn/i,
        /từ chối yêu cầu|yêu cầu .*bị từ chối|request (was )?(denied|rejected)/i
    ];
    if (notices.some(text => refusals.some(pattern => pattern.test(text))))
        return 'blocked';
    if (find('iframe[src*="recaptcha"],input[autocomplete="one-time-code"],input[type="tel"]'))
        return 'verify';
    if (find('input[aria-invalid="true"],select[aria-invalid="true"]') ||
        find('[role="alert"]')?.innerText.trim()) return 'invalid';
    const input = key => find('input[name="' + key + '" i],input[id="' + key + '" i]');
    const first = input('firstName'), last = input('lastName');
    const user = input('username');
    const pass = input('Passwd');
    const repeat = input('PasswdAgain') || input('ConfirmPasswd');
    const day = input('day'), year = input('year');
    const month = find('select#month,select[name="month" i]');
    const gender = find('select#gender,select[name="gender" i]');
    const current = first ? 'name' : day && year ? 'profile' : user ? 'username' :
        pass?.type === 'password' && repeat?.type === 'password' ? 'password' : 'manual';
    if (!step || step !== current || current === 'manual') return current;
    const genderOption = gender && values.gender && [...gender.options].find(o =>
        !o.disabled && values.gender.includes(o.text.trim().toLowerCase()));
    const monthOption = month && values.month && [...month.options].find(o =>
        !o.disabled && Number(o.value) === Number(values.month));
    const pairs = step === 'name' ? [[first, values.first], [last, values.last]] :
                  step === 'profile' ? [[day, values.day], [year, values.year],
                                        [month, monthOption?.value], [gender, genderOption?.value]] :
                  step === 'username' ? [[user, values.username]] :
                  [[pass, values.password], [repeat, values.password]];
    const fields = pairs.filter(([e, v]) => v);
    if (new Set(fields.map(([e]) => e)).size !== fields.length) return 'manual';
    if (!fields.length || fields.some(([e]) => !e || e.disabled || e.readOnly || e.value ||
        (e instanceof HTMLInputElement && !['text', 'password', 'number', 'email'].includes(e.type))))
        return 'manual';
    for (const [e, v] of fields) {
        const prototype = e instanceof HTMLSelectElement ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
        const setter = Object.getOwnPropertyDescriptor(prototype, 'value').set;
        setter.call(e, v);
        e.dispatchEvent(new Event('input', {bubbles:true}));
        e.dispatchEvent(new Event('change', {bubbles:true}));
    }
    const next = [...document.querySelectorAll('button')].filter(b =>
        visible(b) && !b.disabled && b.getAttribute('aria-disabled') !== 'true' &&
        /^(Tiếp theo|Next)$/i.test(b.innerText.trim()));
    if (!fields.every(([e, v]) => e.isConnected && e.value === v)) return 'manual';
    if (step !== 'profile' && next.length === 1 && fields.every(([e]) => e.validity.valid)) {
        next[0].click();
    }
    return 'filled';
}"""


def fill_step(page, completed, name, username, password, profile=None):
    url = urlsplit(page.url)
    if url.scheme != "https" or url.netloc != "accounts.google.com":
        return MANUAL
    path = url.path.split("/")
    if "rejected" in path or "denied" in path:
        return BLOCKED
    if "signup" not in path and not any(part.lower() in ("error", "errorpage") for part in path):
        return MANUAL
    step = page.evaluate(_FORM, {})
    if step in completed:
        return "Bước này đã được điền một lần. Kiểm tra và tiếp tục trên Google."
    if step not in FILLED:
        return {"blocked": BLOCKED, "invalid": INVALID, "verify": VERIFY}.get(step, MANUAL)
    if step == "name":
        if not name:
            return "Nhập họ tên trên trang Google để tiếp tục."
        family, _, given = name.rpartition(" ")
        values = {"first": given, "last": family}
    elif step == "username":
        values = {"username": username}
    elif step == "profile":
        if not profile:
            return PROFILE
        values = profile
    else:
        values = {"password": password}
    # Không ghi đè chỉnh sửa hoặc tự gửi lại nếu Google từ chối.
    outcome = page.evaluate(_FORM, {"step": step, "values": values})
    if outcome == "blocked":
        return BLOCKED
    if outcome != "filled":
        return MANUAL
    completed.add(step)
    return FILLED[step]


def launch_browser(playwright, *, headless=False):
    from playwright.sync_api import Error
    for channel in ("chrome", "msedge"):
        try:
            return playwright.chromium.launch(channel=channel, headless=headless)
        except Error:
            if channel == "msedge":
                raise


def run_signup(name, address, password, stop, notify, profile=None):
    """Chạy ngoài luồng Tk. Không đưa lỗi trình duyệt có thể chứa dữ liệu vào nhật ký."""
    try:
        from playwright.sync_api import Error, sync_playwright
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            try:
                page = browser.new_page(locale="vi-VN")
                page.goto(SIGNUP, wait_until="commit", timeout=20000)
                completed = set()
                previous = None
                blocked = False
                while not stop.is_set() and not page.is_closed():
                    try:
                        page.wait_for_timeout(500)
                        if stop.is_set():
                            break
                        if blocked:
                            continue
                        status = fill_step(page, completed, name, address.partition("@")[0], password, profile)
                        blocked = status == BLOCKED
                    except Error:
                        # Đang điều hướng hoặc người dùng vừa đóng cửa sổ.
                        if not browser.is_connected() or page.is_closed():
                            break
                        if blocked:
                            continue
                        status = MANUAL
                    if status != previous:
                        notify(status)
                        previous = status
                if blocked:
                    return BLOCKED
            finally:
                browser.close()
    except Exception:
        if not stop.is_set():
            return ERROR
    return None
