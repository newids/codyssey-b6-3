"""테스트 전용 환경: 실제 database.db 를 건드리지 않도록 임시 DB 를 쓴다.

app 패키지를 import 하기 "전에" 환경변수를 설정해야 하므로 tests 패키지 초기화에서 처리한다.
"""

import os
import tempfile
from pathlib import Path

_TEST_DB = Path(tempfile.gettempdir()) / "codyssey_b6_3_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["SEED_DEMO_DATA"] = "0"
