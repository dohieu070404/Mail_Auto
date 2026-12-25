"""Biểu mẫu giả trong trình duyệt, chặn tất cả yêu cầu mạng của trang."""
import os
import threading
import unittest
from unittest.mock import Mock, patch

from maildesk.domain import gmail_address, new_username
from maildesk.signup import ERROR, MANUAL, SIGNUP, fill_step, launch_browser, run_signup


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
                for html in ('<input name="Username" value="userchoice">',
                             '<input autocomplete="one-time-code">' + password,
                             '<input type="tel"><input name="firstName">',
                             '<input name="Passwd" type="password">',
                             '<input name="Username" aria-invalid="true">'):
                    self.assertEqual(form(html, steps=set()), MANUAL)
                    self.assertFalse(clicked())
                form('<input name="Username">', "Tôi đồng ý", set())
                self.assertFalse(clicked())
                page.goto("https://example.org/signup")
                form(password, steps=set())
                self.assertEqual(page.locator("input").first.input_value(), "")
                self.assertFalse(clicked())
            finally:
                browser.close()
