"""HTTP 흐름(통합) 테스트: 인증 · 인가(보호 경로) · UI 변화 · 상태 변경 · 전역 예외 처리."""

import html
import re
import unittest

from app.main import app
from tests.asgi_client import Client
from tests.helpers import SessionLocal, make_user, reset_db

PROTECTED_GETS = ["/memos", "/memos/new", "/memos/1", "/memos/1/edit", "/shares", "/members", "/members/1"]
PROTECTED_POSTS = ["/memos", "/memos/1/edit", "/memos/1/delete", "/memos/1/shares", "/shares/1/accept"]


class RoutesTestBase(unittest.TestCase):
    def setUp(self) -> None:
        reset_db()
        with SessionLocal() as db:
            make_user(db, "alice", "alice1234", "앨리스")
            make_user(db, "bob", "bob12345", "밥")
        self.client = Client(app)

    def as_user(self, username: str, password: str) -> Client:
        client = Client(app)
        res = client.login(username, password)
        self.assertEqual(res.status, 303, res.text)
        return client

    def create_memo(self, client: Client, title: str = "첫 메모") -> int:
        res = client.post("/memos", {"title": title, "content": "내용"})
        self.assertEqual(res.status, 303)
        return int(re.search(r"/memos/(\d+)", res.location).group(1))


class AuthFlowTest(RoutesTestBase):
    def test_protected_urls_redirect_anonymous_user_to_login(self):
        for url in PROTECTED_GETS:
            with self.subTest(url=url):
                res = self.client.get(url)
                self.assertEqual(res.status, 303)
                self.assertTrue(res.location.startswith("/login?next="), res.location)
        for url in PROTECTED_POSTS:
            with self.subTest(url=url):
                res = self.client.post(url, {"title": "x"})
                self.assertEqual(res.status, 303)
                self.assertTrue(res.location.startswith("/login"))

    def test_login_page_shows_guide_message_after_redirect(self):
        res = self.client.get("/memos?q=abc")
        self.assertEqual(res.location, "/login?next=/memos%3Fq%3Dabc")
        page = self.client.get(res.location)
        self.assertIn("로그인이 필요한 페이지입니다", page.text)
        self.assertIn('name="next" value="/memos?q=abc"', page.text)

    def test_public_pages_are_open(self):
        for url in ("/", "/login", "/signup"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status, 200)

    def test_login_failure_is_clearly_shown(self):
        res = self.client.login("alice", "wrong-password")
        self.assertEqual(res.status, 401)
        self.assertIn("아이디 또는 비밀번호가 올바르지 않습니다.", res.text)
        self.assertIn('value="alice"', res.text)
        self.assertEqual(self.client.get("/memos").status, 303)  # 여전히 비로그인

    def test_login_success_changes_ui_and_logout_restores_it(self):
        anon_home = self.client.get("/")
        self.assertIn('href="/login"', anon_home.text)
        self.assertNotIn("님 환영합니다", anon_home.text)
        self.assertNotIn('href="/memos"', anon_home.text)  # 핵심 메뉴 숨김

        res = self.client.login("alice", "alice1234")
        self.assertEqual((res.status, res.location), (303, "/memos"))
        page = self.client.get("/memos")
        self.assertEqual(page.status, 200)
        self.assertIn("로그인되었습니다. 앨리스님 환영합니다!", page.text)  # 성공 안내 (flash)
        home = self.client.get("/")
        self.assertIn("앨리스</strong>님 환영합니다", home.text)
        self.assertIn('action="/logout"', home.text)
        self.assertNotIn('href="/login"', home.text)

        res = self.client.post("/logout")
        self.assertEqual((res.status, res.location), (303, "/"))
        self.assertIn("로그아웃되었습니다.", self.client.get("/").text)
        self.assertEqual(self.client.get("/memos").status, 303)

    def test_login_redirects_back_to_next_but_never_off_site(self):
        res = self.client.post("/login", {"username": "alice", "password": "alice1234", "next": "/shares"})
        self.assertEqual(res.location, "/shares")
        other = Client(app)
        res = other.post("/login", {"username": "alice", "password": "alice1234", "next": "https://evil.com"})
        self.assertEqual(res.location, "/memos")

    def test_logged_in_user_skips_login_and_signup_pages(self):
        client = self.as_user("alice", "alice1234")
        self.assertEqual(client.get("/login").status, 303)
        self.assertEqual(client.get("/signup").status, 303)

    def test_tampered_session_cookie_is_rejected(self):
        client = self.as_user("alice", "alice1234")
        client.cookies["session"] = client.cookies["session"][:-4] + "abcd"
        self.assertEqual(client.get("/memos").status, 303)

    def test_session_cookie_is_httponly(self):
        res = self.client.login("alice", "alice1234")
        cookie = next(c for c in res.set_cookies if c.startswith("session="))
        self.assertIn("httponly", cookie.lower())
        self.assertIn("samesite=lax", cookie.lower())

    def test_signup_validates_and_logs_in(self):
        res = self.client.post("/signup", {"username": "alice", "display_name": "x",
                                           "password": "password1", "password_confirm": "password1"})
        self.assertEqual(res.status, 422)
        self.assertIn("이미 사용 중인 아이디입니다.", res.text)
        res = self.client.post("/signup", {"username": "carol", "display_name": "캐롤",
                                           "password": "password1", "password_confirm": "nope"})
        self.assertEqual(res.status, 422)
        self.assertIn("비밀번호 확인이 일치하지 않습니다.", res.text)
        res = self.client.post("/signup", {"username": "carol", "display_name": "캐롤",
                                           "password": "password1", "password_confirm": "password1"})
        self.assertEqual((res.status, res.location), (303, "/memos"))
        self.assertIn("가입을 환영합니다, 캐롤님!", self.client.get("/memos").text)


class MemoShareFlowTest(RoutesTestBase):
    def test_full_flow_login_create_share_accept_and_view(self):
        alice = self.as_user("alice", "alice1234")
        bob = self.as_user("bob", "bob12345")
        memo_id = self.create_memo(alice, "여행 계획")

        detail = alice.get(f"/memos/{memo_id}")
        self.assertIn("메모가 등록되었습니다.", detail.text)
        self.assertIn("앨리스", detail.text)  # N:1 작성자 출력
        self.assertEqual(bob.get(f"/memos/{memo_id}").status, 403)  # 공유 전에는 차단

        res = alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob", "message": "봐줘"})
        self.assertEqual(res.location, f"/memos/{memo_id}")
        detail = alice.get(f"/memos/{memo_id}")
        self.assertIn("밥님에게 공유를 요청했습니다. (상태: 대기중)", detail.text)
        self.assertIn("status-pending", detail.text)  # 1:N 공유 현황 출력

        inbox = bob.get("/shares?box=received&status=pending")
        share_id = int(re.search(r'data-share-id="(\d+)"', inbox.text).group(1))
        self.assertIn(f'action="/shares/{share_id}/accept"', inbox.text)
        self.assertIn("받은 요청 1건 대기중", inbox.text)

        res = bob.post(f"/shares/{share_id}/accept", {"next": "/shares?box=received"})
        self.assertEqual(res.location, "/shares?box=received")
        after = bob.get(res.location)
        self.assertIn("공유 상태가 변경되었습니다: 대기중 → 수락됨", after.text)
        self.assertIn("status-accepted", after.text)
        self.assertNotIn(f'action="/shares/{share_id}/accept"', after.text)  # 버튼 사라짐

        self.assertEqual(bob.get(f"/memos/{memo_id}").status, 200)
        self.assertIn("여행 계획", bob.get("/memos").text)  # 공유받은 메모 목록
        self.assertIn("앨리스님이 공유한 메모입니다", bob.get(f"/memos/{memo_id}").text)

        res = bob.post(f"/shares/{share_id}/accept")  # 이미 수락됨 → 상태 오류 안내
        self.assertIn("'수락됨' 상태에서는 '수락'할 수 없습니다.", html.unescape(bob.get(res.location).text))

    def test_share_request_errors_are_shown_on_detail(self):
        alice = self.as_user("alice", "alice1234")
        memo_id = self.create_memo(alice)
        cases = [("", "공유할 회원을 선택해 주세요."), ("ghost", "'ghost' 회원을 찾을 수 없습니다."),
                 ("alice", "자기 자신에게는 공유할 수 없습니다.")]
        for receiver, message in cases:
            with self.subTest(receiver=receiver):
                alice.post(f"/memos/{memo_id}/shares", {"receiver_username": receiver})
                self.assertIn(message, html.unescape(alice.get(f"/memos/{memo_id}").text))
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob", "message": "x" * 201})
        self.assertIn("메시지는 200자 이하로 입력해 주세요.", alice.get(f"/memos/{memo_id}").text)
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob"})
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob"})
        self.assertIn("이미 대기중이거나 수락된 공유가 있습니다", alice.get(f"/memos/{memo_id}").text)

    def test_other_users_cannot_modify_memo_or_share_state(self):
        alice = self.as_user("alice", "alice1234")
        bob = self.as_user("bob", "bob12345")
        memo_id = self.create_memo(alice)
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob"})
        for url in (f"/memos/{memo_id}/edit", f"/memos/{memo_id}/delete", f"/memos/{memo_id}/shares"):
            with self.subTest(url=url):
                res = bob.post(url, {"title": "해킹", "receiver_username": "alice"})
                self.assertEqual(res.status, 403)
                self.assertIn("접근 권한이 없습니다", res.text)
        self.assertEqual(bob.get(f"/memos/{memo_id}/edit").status, 403)
        self.assertEqual(alice.post("/shares/1/accept").status, 403)  # 보낸 사람은 수락 불가

    def test_edit_delete_and_cascade(self):
        alice = self.as_user("alice", "alice1234")
        bob = self.as_user("bob", "bob12345")
        memo_id = self.create_memo(alice)
        self.assertIn('value="첫 메모"', alice.get(f"/memos/{memo_id}/edit").text)
        self.assertEqual(alice.post(f"/memos/{memo_id}/edit", {"title": ""}).status, 422)
        alice.post(f"/memos/{memo_id}/edit", {"title": "고친 제목"})
        self.assertIn("메모가 수정되었습니다.", alice.get(f"/memos/{memo_id}").text)
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob"})
        res = alice.post(f"/memos/{memo_id}/delete")
        self.assertEqual(res.location, "/memos")
        self.assertEqual(alice.get(f"/memos/{memo_id}").status, 404)
        self.assertIn("받은 요청이 없습니다", bob.get("/shares").text)  # 공유도 함께 삭제

    def test_members_pages_show_relationship_data(self):
        alice = self.as_user("alice", "alice1234")
        memo_id = self.create_memo(alice, "앨리스의 글")
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob"})
        members = alice.get("/members")
        self.assertIn("메모 1개", members.text)
        bob_page = alice.get("/members/2")
        self.assertIn("밥님과 주고받은 공유", bob_page.text)
        self.assertIn("앨리스의 글", bob_page.text)
        self.assertIn("앨리스의 글", alice.get("/members/1").text)  # 내 프로필 → 내 메모
        self.assertEqual(alice.get("/members/999").status, 404)

    def test_home_dashboard_and_sent_box(self):
        alice = self.as_user("alice", "alice1234")
        memo_id = self.create_memo(alice)
        alice.post(f"/memos/{memo_id}/shares", {"receiver_username": "bob"})
        self.assertIn("대기중인 받은 요청", alice.get("/").text)
        sent = alice.get("/shares?box=sent&status=PENDING")
        self.assertIn("요청 취소", sent.text)
        self.assertIn("해당 상태의 받은 요청이 없습니다", alice.get("/shares?status=accepted").text)


class ErrorHandlingTest(RoutesTestBase):
    def test_not_found_and_bad_request_pages(self):
        alice = self.as_user("alice", "alice1234")
        res = alice.get("/no-such-page")
        self.assertEqual(res.status, 404)
        self.assertIn("앨리스</strong>님 환영합니다", res.text)  # 404 화면에서도 로그인 상태 유지
        self.assertEqual(alice.get("/memos/999").status, 404)
        self.assertEqual(alice.get("/memos/abc").status, 400)
        self.assertEqual(alice.post("/shares/999/accept").status, 404)
        self.assertEqual(alice.get("/logout").status, 405)

    def test_user_input_is_html_escaped(self):
        alice = self.as_user("alice", "alice1234")
        memo_id = self.create_memo(alice, "<script>alert(1)</script>")
        detail = alice.get(f"/memos/{memo_id}")
        self.assertNotIn("<script>alert(1)</script>", detail.text)
        self.assertIn("&lt;script&gt;", detail.text)


if __name__ == "__main__":
    unittest.main()
