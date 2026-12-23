"""시연 재생기(demo/motion)가 실제 앱의 동작과 같은 내용을 보여 주는지 확인한다.

생성기는 자기만의 임시 DB 를 쓰므로, 테스트 DB 와 섞이지 않게 별도 프로세스로 실행한다.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOTION = ROOT / "demo" / "motion"
REBUILD = "python demo/motion/build_motion.py 를 다시 실행하세요"


class MotionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = subprocess.run(
            [sys.executable, str(MOTION / "build_motion.py"), "--stdout"],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        if result.returncode:
            raise AssertionError(result.stderr)
        cls.html = result.stdout
        data = cls.html.split("const DATA=", 1)[1]
        cls.data, _ = json.JSONDecoder().raw_decode(data)

    def commands(self, program):
        chapters = next(p["chapters"] for p in self.data["programs"] if p["id"] == program)
        return {c["line"]: c["steps"] for chapter in chapters for c in chapter["cmds"]}

    def outcome(self, program, line):
        """(응답 코드, 6단계 상태)."""
        step = self.commands(program)[line][-1]
        return step["req"]["status"], [s["s"] for s in step["stages"]]

    def test_generated_html_is_up_to_date(self):
        saved = (MOTION / "index.html").read_text(encoding="utf-8")
        self.assertTrue(saved == self.html, REBUILD)

    def test_anonymous_request_stops_at_login_gate(self):
        for program, line in (("eval", "/memos 주소를 직접 입력"), ("eval", "공유함 주소를 다시 입력"),
                              ("code", "로그인 없이 삭제 요청")):
            status, states = self.outcome(program, line)
            self.assertEqual(status, 303, line)
            self.assertEqual(states[2:], ["stop", "skip", "skip", "skip"], line)

    def test_forged_cookie_is_shown_as_signature_mismatch(self):
        status, states = self.outcome("code", "쿠키를 고쳐 앨리스인 척하기")
        self.assertEqual((status, states[0], states[2]), (303, "stop", "stop"))

    def test_authorization_failure_happens_in_service_after_login_gate(self):
        for program, line in (("eval", "공유받지 않은 밥의 메모 열기"), ("code", "보낸 사람이 직접 수락 시도"),
                              ("code", "밥이 같은 메모를 새로고침")):
            status, states = self.outcome(program, line)
            self.assertEqual(status, 403, line)
            self.assertEqual(states[2:5], ["ok", "ok", "stop"], line)

    def test_status_change_is_recorded_from_database(self):
        for program, line, share, before, after in (
            ("eval", "요청 수락", 2, "대기중", "수락됨"), ("eval", "요청 거절", 3, "대기중", "거절됨"),
            ("code", "공유 해제", 1, "수락됨", "해제됨"),
        ):
            step = next(s for s in self.commands(program)[line] if s["op"] == "db")
            self.assertEqual(step["db"]["marks"], {f"s{share}": before}, line)
            self.assertEqual(next(r[4] for r in step["db"]["s"] if r[0] == share), after, line)
            self.assertIn("UPDATE shares SET status", step["stages"][5]["sql"][0])

    def test_deleting_memo_removes_its_shares(self):
        steps = self.commands("code")["메모 삭제"]
        marks = next(s for s in steps if s["op"] == "db")["db"]["marks"]
        self.assertEqual(marks, {"m1": "del", "s1": "del"})
        self.assertNotIn(1, [r[0] for r in steps[-1]["db"]["s"]])

    def test_password_is_never_written_to_database_in_plain_text(self):
        steps = self.commands("bonus")["올바른 비밀번호로 가입"]
        sql = steps[-1]["stages"][5]["sql"][0]
        self.assertIn("$2b$12$", sql)
        self.assertNotIn("carol1234", sql)

    def test_every_step_has_explanation_and_focus(self):
        for program in self.data["programs"]:
            for chapter in program["chapters"]:
                self.assertTrue(chapter["check"], chapter["title"])
                for command in chapter["cmds"]:
                    for step in command["steps"]:
                        self.assertTrue(step["cap"] and step["why"], command["line"])
                        self.assertIn(len(step["at"]), (1, 2), command["line"])


if __name__ == "__main__":
    unittest.main()
