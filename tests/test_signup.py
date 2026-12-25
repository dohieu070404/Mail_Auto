"""Biểu mẫu giả trong trình duyệt, chặn tất cả yêu cầu mạng của trang."""
import os
import threading
import unittest
from unittest.mock import Mock, patch

from maildesk.domain import gmail_address, new_username
from maildesk.signup import (BLOCKED, ERROR, INVALID, MANUAL, SIGNUP, VERIFY, fill_step,
                             launch_browser, profile_fields, run_signup)


class Signup(unittest.TestCase):
    def test_username(self):
        for name in ("", "Đỗ", "A" * 80):
            gmail_address(new_username(name, set()))
        with patch("maildesk.domain.secrets.randbelow", side_effect=[1, 2]):
            self.assertEqual(new_username("Đỗ", {"do0000001"}), "do0000002")

    def test_wrong_page(self):
        for url in ("http://accounts.google.com/signup", SIGNUP.replace(".com", ".com.example"),
                    SIGNUP.replace("signup", "signin"), "https://example.org/?url=" + SIGNUP):
            page = Mock(url=url)
            self.assertEqual(fill_step(page, set(), "An", "demo123", "private"), MANUAL)
            page.evaluate.assert_not_called()

    def test_no_secret_in_error(self):
        with patch("maildesk.signup.launch_browser", side_effect=RuntimeError("private")), \
                patch("playwright.sync_api.sync_playwright"):
            self.assertEqual(run_signup("An", "demo123@gmail.com", "private",
                                        threading.Event(), Mock()), ERROR)
            self.assertNotIn("private", ERROR)

    def test_birthday(self):
        self.assertEqual(profile_fields("", ""), {})
        for invalid in ("31/02/2004", "14/6", "12/12/2999"):
            with self.assertRaises(ValueError):
                profile_fields(invalid, "")

    def test_block_stops_further_filling(self):
        stop = threading.Event()
        with patch("playwright.sync_api.sync_playwright"), \
                patch("maildesk.signup.launch_browser") as launch, \
                patch("maildesk.signup.fill_step", return_value=BLOCKED) as fill:
            page = launch.return_value.new_page.return_value
            page.is_closed.side_effect = [False, False, True]
            notify = Mock()
            self.assertEqual(run_signup("An", "abc123@gmail.com", "test", stop, notify), BLOCKED)
            fill.assert_called_once()
            notify.assert_called_once_with(BLOCKED)
            launch.return_value.close.assert_called_once()

    @unittest.skipUnless(os.environ.get("MAILDESK_TEST_BROWSER") == "1", "Kiểm thử Chrome/Edge tùy chọn")
    def test_signup_refused_in_plain_text(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = launch_browser(pw, headless=True)
            try:
                page = browser.new_page(service_workers="block")
                page.route("**/*", lambda route: route.fulfill(
                    content_type="text/html; charset=utf-8", body="<html></html>"))
                refusal = ("<h1>Lỗi</h1><div>Rất tiếc, chúng tôi không thể tạo "
                           "<span>Tài khoản&nbsp;Google</span> cho bạn.</div>")
                form = '<input name="Username"><button onclick="this.disabled=true">Next</button>'
                for path in ("/signup", "/v3/signup/error", "/ErrorPage"):
                    with self.subTest(path=path):
                        page.goto("https://accounts.google.com" + path)
                        page.set_content(refusal + form)
                        self.assertEqual(fill_step(page, set(), "An", "demo123", "test"), BLOCKED)
                        self.assertEqual(page.locator("input").input_value(), "")
                        self.assertTrue(page.locator("button").is_enabled())
                page.set_content(form)
                self.assertEqual(fill_step(page, set(), "An", "demo123", "test"), MANUAL)
                self.assertEqual(page.locator("input").input_value(), "")
                page.goto(SIGNUP)
                page.set_content('<div hidden>' + refusal + '</div>' + form)
                fill_step(page, set(), "An", "demo123", "test")
                self.assertEqual(page.locator("input").input_value(), "demo123")
            finally:
                browser.close()

    @unittest.skipUnless(os.environ.get("MAILDESK_TEST_BROWSER") == "1", "Kiểm thử Chrome/Edge tùy chọn")
    def test_forms_offline(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = launch_browser(pw, headless=True)
            try:
                page = browser.new_page(service_workers="block")
                page.route("**/*", lambda route: route.fulfill(
                    content_type="text/html; charset=utf-8", body="<html></html>"))
                page.goto(SIGNUP)
                seen = set()

                def form(html, label="Tiếp theo", steps=seen):
                    page.set_content(html + '<button onclick="this.disabled=true">' + label + '</button>')
                    return fill_step(page, steps, "Đỗ Minh An", "demo123", "test-only")

                def clicked():
                    return page.locator("button").is_disabled()

                form('<input name="firstName"><input name="lastName">')
                self.assertTrue(clicked())
                self.assertEqual(page.locator("input").evaluate_all("nodes => nodes.map(n => n.value)"),
                                 ["An", "Đỗ Minh"])
                form('<input name="Username">', "Next")
                self.assertTrue(clicked())
                self.assertEqual(page.locator("input").input_value(), "demo123")
                form('<input name="Username">')
                self.assertFalse(clicked())
                password = ('<input name="Passwd" type="password">'
                            '<input name="PasswdAgain" type="password">')
                form(password)
                self.assertTrue(clicked())
                self.assertEqual(page.locator("input").last.input_value(), "test-only")
                for html, status in (
                        ('<input name="Username" value="userchoice">', MANUAL),
                        ('<input autocomplete="one-time-code">' + password, VERIFY),
                        ('<input type="tel"><input name="firstName">', VERIFY),
                        ('<input name="Passwd" type="password">', MANUAL),
                        ('<input name="Username" aria-invalid="true">', INVALID),
                        ('<div role="alert">Google từ chối yêu cầu</div>' + password, BLOCKED),
                        ('<p>Yêu cầu của bạn đã bị từ chối</p>' + password, BLOCKED),
                        ('<h1>Không thể tạo tài khoản Google</h1>' + password, BLOCKED)):
                    self.assertEqual(form(html, steps=set()), status)
                    self.assertFalse(clicked())
                pending = set()
                form('<input id="username" disabled>', steps=pending)
                self.assertFalse(pending)
                form('<input id="username">', steps=pending)
                self.assertTrue(clicked())
                self.assertEqual(pending, {"username"})
                page.set_content('<input id="day"><select id="month"><option value=""></option>'
                                 '<option value="2">Tháng 2</option></select><input id="year">'
                                 '<select id="gender"><option value=""></option>'
                                 '<option value="f">Nữ</option></select>'
                                 '<button onclick="this.disabled=true">Next</button>')
                fill_step(page, set(), "An", "demo123", "test", profile_fields("29/02/2000", "Nữ"))
                self.assertEqual(page.locator("input, select").evaluate_all("nodes => nodes.map(n => n.value)"),
                                 ["29", "2", "2000", "f"])
                self.assertFalse(clicked())
                form('<input name="Username">', "Tôi đồng ý", set())
                self.assertFalse(clicked())
                page.goto("https://accounts.google.com/v3/signin/rejected")
                self.assertEqual(form(password, steps=set()), BLOCKED)
                self.assertFalse(clicked())
                page.goto("https://example.org/signup")
                form(password, steps=set())
                self.assertEqual(page.locator("input").first.input_value(), "")
                self.assertFalse(clicked())
            finally:
                browser.close()
