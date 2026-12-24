"""시연 재생기 생성기.

    python demo/player/build_motion.py            # demo/player/index.html 을 다시 만든다
    python demo/player/build_motion.py --stdout   # 파일을 쓰지 않고 출력한다 (테스트용)

시연 시나리오를 실제 앱에 요청으로 보내면서 화면 HTML, 호출된 함수, 쓰기 SQL, DB 상태를 기록하고
그 기록을 template.html 에 넣어 파일 하나짜리 HTML 을 만든다. 설명 문구만 사람이 썼고 나머지는 모두 기록이다.

- 임시 DB 를 쓰므로 프로젝트의 database.db 는 바뀌지 않는다.
- 시계는 가짜 시계다 (요청마다 1분). 몇 번을 만들어도 결과가 같다.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import app_env  # noqa: E402  (환경 변수를 정하므로 app 을 쓰는 모듈보다 먼저)
from recorder import Recorder  # noqa: E402
from scenario_bonus import record_bonus  # noqa: E402
from scenario_code import record_code  # noqa: E402
from scenario_eval import record_eval  # noqa: E402

OUTPUT = HERE / "index.html"


def build() -> dict:
    rec = Recorder()
    for record in (record_eval, record_code, record_bonus):
        record(rec)
    css = (app_env.ROOT / "app/static/style.css").read_text(encoding="utf-8")
    return {"css": css, "pages": rec.pages, "programs": rec.programs}


def render() -> str:
    data = json.dumps(build(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (HERE / "template.html").read_text(encoding="utf-8")
    for name in ("player.css", "player.js"):
        template = template.replace(f"/*{name}*/", (HERE / name).read_text(encoding="utf-8"))
    return template.replace("/*DATA*/null", data)


def main() -> None:
    content = render()
    if "--stdout" in sys.argv[1:]:
        sys.stdout.buffer.write(content.encode())
        return
    OUTPUT.write_text(content, encoding="utf-8")
    print(f"{OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
