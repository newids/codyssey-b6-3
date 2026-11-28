"""상태 변경 핵심 로직(ShareService) 단위 테스트: 전이 규칙 · 권한 · 중복 방지."""

import unittest
from datetime import datetime

from app.errors import DuplicateError, ForbiddenError, InvalidInputError, InvalidStateError, NotFoundError
from app.models.share import ShareStatus
from app.schemas.share import ShareRequestForm
from tests.helpers import SessionLocal, make_memo, make_user, reset_db, share_service

FIXED_NOW = datetime(2026, 11, 28, 12, 0, 0)


class ShareServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_db()
        self.db = SessionLocal()
        self.alice = make_user(self.db, "alice")
        self.bob = make_user(self.db, "bob")
        self.carol = make_user(self.db, "carol")
        self.memo = make_memo(self.db, self.alice, "공유할 메모")
        self.service = share_service(self.db)
        self.service.clock = lambda: FIXED_NOW

    def tearDown(self) -> None:
        self.db.close()

    def _request(self, to: str = "bob"):
        return self.service.request_share(
            self.alice, self.memo.id, ShareRequestForm(receiver_username=to, message="봐줘")
        )

    def test_new_request_starts_pending(self):
        share = self._request()
        self.assertEqual(share.status, ShareStatus.PENDING)
        self.assertIsNone(share.responded_at)
        self.assertEqual((share.sender.username, share.receiver.username), ("alice", "bob"))

    def test_receiver_accepts_pending_and_result_has_before_after(self):
        share = self._request()
        result = self.service.transition(self.bob, share.id, "accept")
        self.assertEqual((result.before, result.after), (ShareStatus.PENDING, ShareStatus.ACCEPTED))
        self.assertEqual(result.share.responded_at, FIXED_NOW)

    def test_all_allowed_transitions(self):
        cases = [("reject", "bob", ShareStatus.REJECTED), ("cancel", "alice", ShareStatus.CANCELED)]
        for action, actor, expected in cases:
            with self.subTest(action=action):
                share = self._request()
                user = self.bob if actor == "bob" else self.alice
                self.assertEqual(self.service.transition(user, share.id, action).after, expected)
        share = self._request()
        self.service.transition(self.bob, share.id, "accept")
        self.assertEqual(self.service.transition(self.alice, share.id, "revoke").after, ShareStatus.REVOKED)

    def test_finished_request_cannot_change_again(self):
        share = self._request()
        self.service.transition(self.bob, share.id, "reject")
        with self.assertRaises(InvalidStateError):
            self.service.transition(self.bob, share.id, "accept")
        with self.assertRaises(InvalidStateError):
            self.service.transition(self.alice, share.id, "revoke")

    def test_only_the_right_party_can_act(self):
        share = self._request()
        with self.assertRaises(ForbiddenError):
            self.service.transition(self.alice, share.id, "accept")  # 보낸 사람은 수락 불가
        with self.assertRaises(ForbiddenError):
            self.service.transition(self.carol, share.id, "reject")  # 제3자
        with self.assertRaises(ForbiddenError):
            self.service.transition(self.bob, share.id, "cancel")    # 받은 사람은 취소 불가

    def test_unknown_action_or_share_is_not_found(self):
        share = self._request()
        with self.assertRaises(NotFoundError):
            self.service.transition(self.bob, share.id, "explode")
        with self.assertRaises(NotFoundError):
            self.service.transition(self.bob, 999, "accept")

    def test_duplicate_active_request_is_blocked_but_allowed_after_reject(self):
        share = self._request()
        with self.assertRaises(DuplicateError):
            self._request()
        self.service.transition(self.bob, share.id, "reject")
        self.assertEqual(self._request().status, ShareStatus.PENDING)

    def test_invalid_receiver(self):
        with self.assertRaises(InvalidInputError):
            self._request(to="nobody")
        with self.assertRaises(InvalidInputError):
            self._request(to="alice")

    def test_only_author_can_share_and_memo_must_exist(self):
        form = ShareRequestForm(receiver_username="carol")
        with self.assertRaises(ForbiddenError):
            self.service.request_share(self.bob, self.memo.id, form)
        with self.assertRaises(NotFoundError):
            self.service.request_share(self.alice, 999, form)

    def test_db_index_blocks_duplicate_active_share_even_if_service_check_is_skipped(self):
        self._request()
        with self.assertRaises(DuplicateError):  # 동시 요청 상황: 서비스 검사를 건너뛰고 바로 INSERT
            self.service.shares.create(self.memo.id, self.alice.id, self.bob.id, "")

    def test_conditional_update_rejects_stale_state(self):
        share = self._request()
        orm_share = self.service.shares.find_by_id(share.id)
        self.service.transition(self.bob, share.id, "accept")
        # 다른 요청이 "아직 대기중"이라고 믿고 취소를 시도하는 상황
        changed = self.service.shares.update_status(
            orm_share, ShareStatus.PENDING, ShareStatus.CANCELED, FIXED_NOW)
        self.assertFalse(changed)

    def test_available_actions_depend_on_viewer(self):
        share = self._request()
        received = self.service.list_items(self.bob, received=True)
        sent = self.service.list_items(self.alice, received=False)
        self.assertEqual([a.name for a in received[0].actions], ["accept", "reject"])
        self.assertEqual([a.name for a in sent[0].actions], ["cancel"])
        self.assertEqual(self.service.pending_count(self.bob), 1)
        self.service.transition(self.bob, share.id, "accept")
        self.assertEqual(self.service.list_items(self.bob, received=True, status=ShareStatus.PENDING), [])
        self.assertEqual(len(self.service.list_between(self.bob, self.alice.id)), 1)


if __name__ == "__main__":
    unittest.main()
