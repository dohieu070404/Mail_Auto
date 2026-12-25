"""Hỗ trợ điền một biểu mẫu đăng ký Gmail trong cửa sổ riêng."""
from urllib.parse import urlsplit

SIGNUP = "https://accounts.google.com/signup"
MANUAL = "Tiếp tục trong trình duyệt. Bạn tự nhập thông tin cá nhân, xác minh và xem điều khoản."
ERROR = ("Không mở được phiên điền tự động. Kiểm tra Chrome hoặc Edge và kết nối mạng. "
         "Bạn vẫn có thể chọn dòng đã lưu rồi bấm Mở đăng ký Google.")

# Chỉ thao tác với biểu mẫu đăng ký trên trang chính. Kiểm tra lại ngay
# trong tài liệu để tránh điền sang trang khác khi trình duyệt chuyển bước.
_FORM = r"""({step, values}) => {
    if (location.origin !== 'https://accounts.google.com' ||
        !location.pathname.split('/').includes('signup') || window !== top) return 'manual';
    const visible = e => e && e.getClientRects().length && getComputedStyle(e).visibility === 'visible';
    const find = selector => [...document.querySelectorAll(selector)].find(visible);
    if (find('iframe[src*="recaptcha"],input[autocomplete="one-time-code"],input[type="tel"],' +
             'input[aria-invalid="true"],[role="alert"]:not(:empty)')) return 'manual';
    const first = find('input[name="firstName"]');
    const last = find('input[name="lastName"]');
    const user = find('input[name="Username"],input[name="username"]');
    const pass = find('input[type="password"][name="Passwd"]');
    const repeat = find('input[type="password"][name="PasswdAgain"],input[type="password"][name="ConfirmPasswd"]');
    const current = first ? 'name' : user ? 'username' : pass && repeat ? 'password' : 'manual';
    if (!step || step !== current || current === 'manual') return current;
    const pairs = step === 'name' ? [[first, values.first], [last, values.last]] :
                  step === 'username' ? [[user, values.username]] :
                  [[pass, values.password], [repeat, values.password]];
    const fields = pairs.filter(([e, v]) => v);
    if (!fields.length || fields.some(([e]) => !e || e.disabled || e.readOnly || e.value)) return 'manual';
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    for (const [e, v] of fields) {
        setter.call(e, v);
        e.dispatchEvent(new Event('input', {bubbles:true}));
        e.dispatchEvent(new Event('change', {bubbles:true}));
    }
    const next = [...document.querySelectorAll('button')].filter(b =>
        visible(b) && !b.disabled && b.getAttribute('aria-disabled') !== 'true' &&
        /^(Tiếp theo|Next)$/i.test(b.innerText.trim()));
    if (next.length === 1 && fields.every(([e, v]) => e.isConnected && e.value === v && e.validity.valid)) {
        next[0].click();
    }
    return 'filled';
}"""


def fill_step(page, completed, name, username, password):
    url = urlsplit(page.url)
    if (url.scheme != "https" or url.netloc != "accounts.google.com"
            or "signup" not in url.path.split("/")):
        return MANUAL
    step = page.evaluate(_FORM, {})
    if step in completed or step not in ("name", "username", "password"):
        return MANUAL
    if step == "name":
        if not name:
            return "Nhập họ tên trên trang Google để tiếp tục."
        family, _, given = name.rpartition(" ")
        values = {"first": given, "last": family}
    elif step == "username":
        values = {"username": username}
    else:
        values = {"password": password}
    # Không ghi đè chỉnh sửa hoặc tự gửi lại nếu Google từ chối.
    completed.add(step)
    if page.evaluate(_FORM, {"step": step, "values": values}) != "filled":
        return MANUAL
    return {"name": "Đã điền họ tên. Hãy nhập ngày sinh và giới tính trên trang Google.",
            "username": "Đã điền tên Gmail. Nếu tên đã được dùng, hãy chọn tên khác trên trang Google.",
            "password": "Đã điền mật khẩu. Bạn tự xác minh và xem điều khoản trên trang Google."}[step]


def launch_browser(playwright, *, headless=False):
    from playwright.sync_api import Error
    for channel in ("chrome", "msedge"):
        try:
            return playwright.chromium.launch(channel=channel, headless=headless)
        except Error:
            if channel == "msedge":
                raise


def run_signup(name, address, password, stop, notify):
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
                while not stop.is_set() and not page.is_closed():
                    try:
                        page.wait_for_timeout(500)
                        if stop.is_set():
                            break
                        status = fill_step(page, completed, name, address.partition("@")[0], password)
                    except Error:
                        # Đang điều hướng hoặc người dùng vừa đóng cửa sổ.
                        if not browser.is_connected() or page.is_closed():
                            break
                        status = MANUAL
                    if status != previous:
                        notify(status)
                        previous = status
            finally:
                browser.close()
    except Exception:
        if not stop.is_set():
            return ERROR
    return None
