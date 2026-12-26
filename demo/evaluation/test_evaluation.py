"""평가 답변 영상 검사: python -m unittest discover -s demo/evaluation

질문이 평가항목 문서와 같은지, 대본만 고치고 소리나 시간표를 다시 만들지 않은 곳은 없는지 확인한다.
"""
import hashlib
import json
import re
import unittest
from pathlib import Path

import content

HERE = Path(__file__).resolve().parent
SITE = "https://newids.github.io/codyssey-b6-3/"
REPOSITORY = "https://github.com/newids/codyssey-b6-3"
EXPECTED_COUNTS = [7, 4, 4, 5]
READABLE_PER_SECOND = 9  # 이보다 빨리 지나가는 자막은 읽기 어렵다(초당 한글 글자 수)


def timeline() -> dict:
    text = (HERE / "timeline.js").read_text(encoding="utf-8")
    return {name: json.loads(re.search(rf"const {name} = (.+?);\n", text, re.S)[1])
            for name in ("AUDIO_SHA256", "DURATION", "STARTS", "ITEMS")}


def reading_length(text: str) -> float:
    """글자 수. 영문, 숫자, 기호는 반 글자로 센다."""
    return sum(0.5 if char.isascii() else 1 for char in text if char != " ")


class EvaluationFilmTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.timeline = timeline()
        cls.items = cls.timeline["ITEMS"]
        cls.questions = [item for item in cls.items if item["question"]]

    def test_film_covers_every_question_of_the_original(self):
        # content.py 의 해석에 기대지 않고, 원문에서 물음표로 끝나는 줄을 따로 센다
        lines = content.SOURCE.read_text(encoding="utf-8").splitlines()
        original = [line.strip() for line in lines if line.strip().endswith("?")]
        self.assertEqual(len(original), sum(EXPECTED_COUNTS))
        self.assertEqual(len(self.questions), len(original))
        for item, line in zip(self.questions, original):
            with self.subTest(item["id"]):
                self.assertEqual(re.sub(r"^(?:[-*]|\d+[.)])\s+", "", line), item["question"])

    def test_question_numbers_follow_the_original_groups(self):
        expected = [f"{g}-{n}" for g, count in enumerate(EXPECTED_COUNTS, 1) for n in range(1, count + 1)]
        self.assertEqual([item["id"] for item in self.questions], expected)

    def test_timeline_was_rebuilt_after_the_script_changed(self):
        for scene, item in zip(content.scenes(), self.items, strict=True):
            with self.subTest(scene["id"]):
                for key in ("id", "name", "question", "ask", "note"):
                    self.assertEqual(scene[key], item[key])
                self.assertEqual(list(scene["basis"]), item["basis"])
                self.assertEqual([tuple(line) for line in scene["lines"]], [(line["text"], line["voice"]) for line in item["lines"]])

    def test_audio_matches_the_timeline(self):
        digest = hashlib.sha256((HERE / "evaluation.m4a").read_bytes()).hexdigest()
        self.assertEqual(digest, self.timeline["AUDIO_SHA256"])

    def test_every_caption_stays_long_enough_to_read(self):
        for item in self.items:
            ends = [line["at"] for line in item["lines"][1:]] + [item["end"]]
            for line, end in zip(item["lines"], ends):
                with self.subTest(line["text"]):
                    self.assertGreaterEqual((end - line["at"]) * READABLE_PER_SECOND, reading_length(line["text"]))

    def test_basis_files_exist(self):
        for item in self.items:
            for path in item["basis"]:
                with self.subTest(path):
                    self.assertTrue((content.ROOT / path).exists())

    def test_every_item_has_a_scene(self):
        source = "".join(path.read_text(encoding="utf-8") for path in sorted(HERE.glob("scenes-*.js")))
        self.assertEqual(sorted(re.findall(r'^answer\("([^"]+)"', source, re.M)), sorted(item["id"] for item in self.items))

    def test_players_link_to_each_other_and_the_repository(self):
        pages = {"": "player", "video/": "video", "evaluation/": "evaluation"}
        for own, folder in pages.items():
            html = (content.ROOT / "demo" / folder / "index.html").read_text(encoding="utf-8")
            for target in [SITE + path for path in pages if path != own] + [REPOSITORY]:
                with self.subTest(page=folder, target=target):
                    self.assertIn(f'href="{target}"', html)


if __name__ == "__main__":
    unittest.main()
