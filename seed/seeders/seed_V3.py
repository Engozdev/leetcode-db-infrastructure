import os
import sys
import time
import psycopg2
from faker import Faker
from datetime import timedelta

def run():
    # 1) Проверяем ENV
    APP_ENV = os.getenv("APP_ENV", "prod")
    if APP_ENV != "dev":
        print(f"[V3] ENV={APP_ENV}, skipping V3 seeds.")
        sys.exit(0)

    # 2) Параметры подключения
    DB_PARAMS = {
        "host":     os.getenv("PGHOST", "haproxy"),
        "port":     os.getenv("PGPORT", "5432"),
        "user":     os.getenv("POSTGRES_USER", "user"),
        "password": os.getenv("POSTGRES_PASSWORD", "password"),
        "dbname":   os.getenv("POSTGRES_DB", "pg_design"),
    }

    SEED_COUNT = int(os.getenv("SEED_COUNT", "100"))
    faker = Faker()

    def wait_for_db(retries=10, delay=2):
        for _ in range(retries):
            try:
                conn = psycopg2.connect(**DB_PARAMS)
                conn.close()
                return
            except Exception as e:
                print(f"[V3] DB not ready ({e}), retry in {delay}s...")
                time.sleep(delay)
        print("[V3] Cannot connect to DB, exiting.")
        sys.exit(1)

    wait_for_db()

    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # 3) Берём все user_ids, problem_ids, company_ids из уже существующих таблиц
    # -------------------------------------------------------------------
    cur.execute("SELECT user_id FROM Users")
    user_ids = [r[0] for r in cur.fetchall()]

    cur.execute("SELECT problem_id FROM Problems")
    problem_ids = [r[0] for r in cur.fetchall()]

    cur.execute("SELECT company_id FROM Companies")
    company_ids = [r[0] for r in cur.fetchall()]

    # -------------------------------------------------------------------
    # 4) Берём role_map (для UserRoles) и badge_ids
    # -------------------------------------------------------------------
    cur.execute("SELECT role_id, name FROM Roles")
    role_map = { name: rid for (rid, name) in cur.fetchall() }

    # -------------------------------------------------------------------
    # 5) Seed Contests
    # -------------------------------------------------------------------
    contest_ids = []
    for _ in range(max(1, SEED_COUNT // 20)):
        name  = faker.unique.catch_phrase()
        start = faker.date_time_between(start_date='-30d', end_date='-1d')
        end   = start + timedelta(hours=faker.random_int(1,5))
        cur.execute("""
            INSERT INTO Contests(name, start_time, end_time)
            VALUES (%s, %s, %s)
            RETURNING contest_id
        """, [name, start, end])
        contest_ids.append(cur.fetchone()[0])

    cur.execute("SELECT contest_id FROM Contests")
    contest_ids = [r[0] for r in cur.fetchall()]
    conn.commit()

    # -------------------------------------------------------------------
    # 6) Seed ContestProblems и ContestParticipants
    # -------------------------------------------------------------------
    for cid in contest_ids:
        # 3–5 случайных задач из problem_ids
        chosen_probs = faker.random_sample(elements=problem_ids, length=faker.random_int(3,5))
        for order, pid in enumerate(chosen_probs, start=1):
            cur.execute("""
                INSERT INTO ContestProblems(contest_id, problem_id, display_order)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
            """, [cid, pid, order])

        # 5–15 участников (random subset из user_ids)
        sampled_users = faker.random_sample(elements=user_ids, length=faker.random_int(5,15))
        for uid in sampled_users:
            cur.execute("""
                INSERT INTO ContestParticipants(contest_id, user_id, score, rank)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            """, [
                cid,
                uid,
                faker.random_int(0, 1000),
                None
            ])
    conn.commit()

    # -------------------------------------------------------------------
    # 7) Seed CompanyProblems (связка Companies ↔ Problems)
    # -------------------------------------------------------------------
    for cid in company_ids:
        # У каждой компании 1–5 случайных задач
        chosen_probs = faker.random_sample(elements=problem_ids, length=faker.random_int(1,5))
        for pid in chosen_probs:
            cur.execute("""
                INSERT INTO CompanyProblems(company_id, problem_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, [cid, pid])
    conn.commit()

    # -------------------------------------------------------------------
    # 8) Seed Badges & UserBadges
    # -------------------------------------------------------------------
    badge_names = ["First Solve", "Contest Winner", "Daily Streak", "Problem Author"]
    for bname in badge_names:
        cur.execute("""
            INSERT INTO Badges(name, description)
            VALUES (%s, %s)
            ON CONFLICT (name) DO NOTHING
        """, [bname, faker.sentence(nb_words=4)])

    cur.execute("SELECT badge_id FROM Badges")
    badge_ids = [r[0] for r in cur.fetchall()]
    conn.commit()

    # Выдаём рандомные бейджи ~30% всех пользователей
    for uid in user_ids:
        if faker.boolean(chance_of_getting_true=30):
            bid = faker.random_element(elements=badge_ids)
            cur.execute("""
                INSERT INTO UserBadges(user_id, badge_id, awarded_at)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
            """, [uid, bid, faker.date_time_between(start_date='-30d', end_date='now')])
    conn.commit()

    # -------------------------------------------------------------------
    # 9) Seed UserAchievements
    # -------------------------------------------------------------------
    for uid in user_ids:
        cur.execute("""
            INSERT INTO UserAchievements(user_id, solved_problems, contest_wins, daily_streak)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (user_id) DO NOTHING
        """, [
            uid,
            faker.random_int(0, SEED_COUNT),
            faker.random_int(0, SEED_COUNT // 10),
            faker.random_int(0, 30)
        ])
    conn.commit()

    # -------------------------------------------------------------------
    # 10) Seed UserRoles (каждому – роль “user”, у 5% – “admin” или “moderator”)
    # -------------------------------------------------------------------
    for uid in user_ids:
        # ВСЕМ выдаём роль “user”
        cur.execute("""
            INSERT INTO UserRoles(user_id, role_id)
            VALUES (%s, %s)
            ON CONFLICT DO NOTHING
        """, [uid, role_map["user"]])

        # У ~5% give admin или moderator
        if faker.boolean(chance_of_getting_true=5):
            rname = faker.random_element(elements=["admin", "moderator"])
            cur.execute("""
                INSERT INTO UserRoles(user_id, role_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, [uid, role_map[rname]])
    conn.commit()

    # -------------------------------------------------------------------
    # 11) Seed Notifications
    # -------------------------------------------------------------------
    for uid in user_ids:
        for _ in range(faker.random_int(0,3)):
            cur.execute("""
                INSERT INTO Notifications(user_id, content, is_read, created_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            """, [
                uid,
                faker.sentence(nb_words=8),
                faker.boolean(chance_of_getting_true=50),
                faker.date_time_between(start_date='-30d', end_date='now')
            ])
    conn.commit()

    # -------------------------------------------------------------------
    # 12) Seed Subscriptions
    # -------------------------------------------------------------------
    for uid in user_ids:
        plan  = "Premium" if faker.boolean(chance_of_getting_true=20) else "Free"
        start = faker.date_between(start_date='-60d', end_date='-1d')
        end   = None
        if plan == "Premium" and faker.boolean(chance_of_getting_true=50):
            end = start + timedelta(days=faker.random_int(1,90))

        cur.execute("""
            INSERT INTO Subscriptions(user_id, plan, start_date, end_date)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT DO NOTHING
        """, [uid, plan, start, end])

    conn.commit()
    cur.close()
    conn.close()
    print("[V3] Seeding complete.")
