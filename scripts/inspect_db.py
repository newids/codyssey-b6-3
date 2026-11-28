"""database.db 를 표준 라이브러리(sqlite3, 순수 SQL)로 직접 확인한다.

사용법: python scripts/inspect_db.py [DB 경로]   (기본값: 프로젝트 루트의 database.db)
ORM 을 거치지 않으므로 "정말 DB 에 저장됐는지 / FK 로 연결됐는지" 증명용이다.
"""

import sqlite3
import sys
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "database.db"

QUERIES = {
    "users (비밀번호는 bcrypt 해시 앞 20자만)": (
        "SELECT id, username, display_name, substr(password_hash, 1, 20) || '...' FROM users ORDER BY id"
    ),
    "memos JOIN users (N:1 작성자)": (
        "SELECT m.id, m.title, u.username AS author FROM memos m JOIN users u ON u.id = m.author_id ORDER BY m.id"
    ),
    "shares JOIN memos/users (공유 상태)": (
        "SELECT s.id, m.title, su.username AS sender, ru.username AS receiver, s.status, s.responded_at "
        "FROM shares s JOIN memos m ON m.id = s.memo_id "
        "JOIN users su ON su.id = s.sender_id JOIN users ru ON ru.id = s.receiver_id ORDER BY s.id"
    ),
}


def main() -> int:
    db_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    if not db_path.exists():
        print(f"DB 파일이 없습니다: {db_path}\n먼저 서버를 한 번 실행하세요 (uvicorn app.main:app).")
        return 1
    with sqlite3.connect(db_path) as conn:
        print(f"DB 파일: {db_path}\n")
        print("[테이블 스키마]")
        for (sql,) in conn.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY name"):
            print(sql, end="\n\n")
        for title, query in QUERIES.items():
            cursor = conn.execute(query)
            headers = [d[0] for d in cursor.description]
            rows = cursor.fetchall()
            print(f"[{title}] {len(rows)}건")
            print(" | ".join(headers))
            for row in rows:
                print(" | ".join(str(v) for v in row))
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
