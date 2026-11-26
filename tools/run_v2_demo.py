"""v2 演示服务：准备一个带"年级限定 / 直接报名 / 审核"三类活动的库，然后启动 Web。

    python tools/run_v2_demo.py [--port 5055] [--db instance/v2_demo.sqlite] [--reset]

环境变量 CAMPUSEVENT_MAIL_FAIL=1 时，邮件通道会强制失败，用于演示 CR2-03。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from app.domain import repository as repo            # noqa: E402
from app.domain.entities import Activity             # noqa: E402
from app.web import create_app                       # noqa: E402

DEMO_ACTIVITIES = [
    ("校运动会志愿者（仅限大二大三）", "志愿服务", "2026-12-20 09:00", "东区操场", 3, "GRADE_LIMITED"),
    ("程序设计竞赛宣讲会", "讲座", "2026-12-08 19:00", "图书馆报告厅", 2, "DIRECT"),
    ("创新创业训练营", "培训", "2026-12-12 14:00", "工程训练中心", 5, "APPROVAL"),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5055)
    ap.add_argument("--db", default=str(BASE / "instance" / "v2_demo.sqlite"))
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    db = Path(args.db)
    if args.reset and db.exists():
        db.unlink()
    conn = repo.connect(str(db))
    repo.ensure_students(conn)
    if not repo.list_activities(conn):
        for title, cat, start, loc, cap, policy in DEMO_ACTIVITIES:
            repo.insert_activity(conn, Activity(None, title, cat, start, loc, cap, policy))
    conn.commit()
    conn.close()

    app = create_app({"DATABASE": str(db)})
    print(f"v2 demo: http://127.0.0.1:{args.port}  (mail_fail={os.environ.get('CAMPUSEVENT_MAIL_FAIL')})")
    app.run(host="127.0.0.1", port=args.port, debug=False)


if __name__ == "__main__":
    main()
