"""모델 연관관계 · 삭제 정책(cascade) · 인증/메모 서비스 단위 테스트."""

import unittest

from pydantic import ValidationError
from sqlalchemy import func, select

from app.auth.security import hash_password, verify_password
from app.auth.session import safe_next_path
from app.errors import DuplicateError, ForbiddenError, NotFoundError
from app.models import Memo, Share, User
from app.repositories.user_repository import UserRepository
from app.schemas.memo import MemoForm
from app.schemas.share import ShareRequestForm
from app.schemas.user import LoginForm, SignupForm
from app.seed import seed_demo_data
from app.services.auth_service import AuthService
from app.services.member_service import MemberService
from tests.helpers import SessionLocal, make_memo, make_user, memo_service, reset_db, share_service


class RelationshipTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_db()
        self.db = SessionLocal()
        self.alice = make_user(self.db, "alice")
        self.bob = make_user(self.db, "bob")

    def tearDown(self) -> None:
        self.db.close()

    def _count(self, model) -> int:
        return self.db.scalar(select(func.count(model.id)))

    def test_bidirectional_relationships_are_in_sync(self):
        memo = Memo(title="t", content="c", author=self.alice)  # N:1 쪽에서 설정
        self.assertIn(memo, self.alice.memos)                    # 1:N 쪽에 자동 반영(back_populates)
        share = Share(memo=memo, sender=self.alice, receiver=self.bob)
        self.assertIn(share, memo.shares)
        self.assertIn(share, self.bob.received_shares)
        self.assertIn(share, self.alice.sent_shares)
        self.db.add(memo)
        self.db.commit()
        self.assertEqual(share.memo_id, memo.id)

    def test_deleting_memo_cascades_to_shares(self):
        memo = make_memo(self.db, self.alice)
        share_service(self.db).request_share(self.alice, memo.id, ShareRequestForm(receiver_username="bob"))
        memo_service(self.db).delete_memo(self.alice, memo.id)
        self.assertEqual(self._count(Share), 0)

    def test_deleting_user_cascades_to_memos_and_shares(self):
        memo = make_memo(self.db, self.alice)
        bob_memo = make_memo(self.db, self.bob)
        shares = share_service(self.db)
        shares.request_share(self.alice, memo.id, ShareRequestForm(receiver_username="bob"))
        shares.request_share(self.bob, bob_memo.id, ShareRequestForm(receiver_username="alice"))
        UserRepository(self.db).delete(self.db.get(User, self.alice.id))
        self.assertEqual(self._count(Memo), 1)   # bob 의 메모만 남는다
        self.assertEqual(self._count(Share), 0)  # 보낸·받은 공유 모두 정리

    def test_member_service_counts_memos(self):
        make_memo(self.db, self.alice)
        make_memo(self.db, self.alice)
        members = {m.user.username: m.memo_count for m in MemberService(UserRepository(self.db)).list_members()}
        self.assertEqual(members, {"alice": 2, "bob": 0})
        self.assertEqual(MemberService(UserRepository(self.db)).get_member(self.alice.id).memo_count, 2)
        with self.assertRaises(NotFoundError):
            MemberService(UserRepository(self.db)).get_member(999)


class MemoPermissionTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_db()
        self.db = SessionLocal()
        self.alice = make_user(self.db, "alice")
        self.bob = make_user(self.db, "bob")
        self.memo = make_memo(self.db, self.alice, "앨리스 메모")
        self.memos = memo_service(self.db)

    def tearDown(self) -> None:
        self.db.close()

    def test_other_user_cannot_read_until_share_is_accepted(self):
        with self.assertRaises(ForbiddenError):
            self.memos.get_memo(self.bob, self.memo.id)
        shares = share_service(self.db)
        share = shares.request_share(self.alice, self.memo.id, ShareRequestForm(receiver_username="bob"))
        with self.assertRaises(ForbiddenError):
            self.memos.get_memo(self.bob, self.memo.id)  # 대기중이면 아직 못 봄
        shares.transition(self.bob, share.id, "accept")
        self.assertEqual(self.memos.get_memo(self.bob, self.memo.id).title, "앨리스 메모")
        self.assertEqual([m.title for m in self.memos.list_shared_with_me(self.bob)], ["앨리스 메모"])
        shares.transition(self.alice, share.id, "revoke")
        with self.assertRaises(ForbiddenError):
            self.memos.get_memo(self.bob, self.memo.id)  # 해제되면 다시 못 봄

    def test_only_author_can_edit_or_delete(self):
        form = MemoForm(title="x")
        with self.assertRaises(ForbiddenError):
            self.memos.update_memo(self.bob, self.memo.id, form)
        with self.assertRaises(ForbiddenError):
            self.memos.delete_memo(self.bob, self.memo.id)
        with self.assertRaises(NotFoundError):
            self.memos.get_memo(self.alice, 999)
        self.assertEqual(self.memos.update_memo(self.alice, self.memo.id, form).title, "x")

    def test_list_is_scoped_to_owner_and_searchable(self):
        make_memo(self.db, self.alice, "장보기")
        make_memo(self.db, self.bob, "밥의 메모")
        self.assertEqual(len(self.memos.list_my_memos(self.alice)), 2)
        self.assertEqual([m.title for m in self.memos.list_my_memos(self.alice, " 장보기 ")], ["장보기"])


class AuthTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_db()
        self.db = SessionLocal()
        self.service = AuthService(UserRepository(self.db))

    def tearDown(self) -> None:
        self.db.close()

    def test_password_is_hashed_and_verified(self):
        hashed = hash_password("secret123")
        self.assertNotIn("secret123", hashed)
        self.assertTrue(verify_password("secret123", hashed))
        self.assertFalse(verify_password("wrong", hashed))
        self.assertFalse(verify_password("x" * 100, hashed))  # 72바이트 초과도 예외 없이 실패

    def test_register_and_authenticate(self):
        make_user(self.db, "alice", "alice1234")
        self.assertIsNotNone(self.service.authenticate(LoginForm(username=" Alice ", password="alice1234")))
        self.assertIsNone(self.service.authenticate(LoginForm(username="alice", password="nope")))
        self.assertIsNone(self.service.authenticate(LoginForm(username="ghost", password="alice1234")))
        with self.assertRaises(DuplicateError):
            make_user(self.db, "alice")

    def test_unique_username_violation_becomes_duplicate_error(self):
        make_user(self.db, "alice")
        with self.assertRaises(DuplicateError):  # 동시 가입: 사전 검사를 건너뛰고 바로 INSERT
            UserRepository(self.db).create("alice", "다른 앨리스", hash_password("password123"))

    def test_signup_validation(self):
        bad = [
            dict(username="A!", display_name="x", password="password1", password_confirm="password1"),
            dict(username="okname", display_name=" ", password="password1", password_confirm="password1"),
            dict(username="okname", display_name="x", password="short", password_confirm="short"),
            dict(username="okname", display_name="x", password="password1", password_confirm="password2"),
            dict(username="okname", display_name="x", password="가" * 30, password_confirm="가" * 30),
        ]
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValidationError):
                SignupForm(**data)

    def test_safe_next_path_blocks_open_redirect(self):
        self.assertEqual(safe_next_path("/memos/3"), "/memos/3")
        for evil in ("https://evil.com", "//evil.com", "/\\evil.com", "", None):
            self.assertEqual(safe_next_path(evil), "/memos")

    def test_seed_creates_demo_data_once(self):
        self.assertTrue(seed_demo_data(self.db))
        self.assertFalse(seed_demo_data(self.db))
        self.assertIsNotNone(self.service.authenticate(LoginForm(username="alice", password="alice1234")))
        self.assertIsNotNone(self.service.authenticate(LoginForm(username="bob", password="bob12345")))


if __name__ == "__main__":
    unittest.main()
