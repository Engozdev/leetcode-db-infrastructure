import os
import sys
import time
import psycopg2
from faker import Faker

def run():
    # 1) Если не dev‑окружение – выходим
    APP_ENV = os.getenv("APP_ENV", "prod")
    if APP_ENV != "dev":
        print(f"[V2] ENV={APP_ENV}, skipping V2 seeds.")
        sys.exit(0)

    # 2) Подключение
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
                print(f"[V2] DB not ready ({e}), retrying in {delay}s...")
                time.sleep(delay)
        print("[V2] Cannot connect to DB, exiting.")
        sys.exit(1)

    wait_for_db()

    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # 3) Берём список user_ids (они уже созданы в V1)
    # -------------------------------------------------------------------
    cur.execute("SELECT user_id FROM Users")
    user_ids = [r[0] for r in cur.fetchall()]

    # 4) Берём lang_map (для Submissions и UserSolutions):
    cur.execute("SELECT language_id, name FROM Languages")
    lang_map = { name: lid for (lid, name) in cur.fetchall() }
    all_language_ids = list(lang_map.values())

    # -------------------------------------------------------------------
    # 5) Seed Followers (пример: каждый пользователь подписан на 2–5 других)
    # -------------------------------------------------------------------
    for uid in user_ids:
        # выдаём 2-5 подписок на других пользователей (без самоподписки)
        possible_targets = [x for x in user_ids if x != uid]
        samples = faker.random_sample(elements=possible_targets, length=faker.random_int(2,5))
        for target in samples:
            cur.execute("""
                INSERT INTO Followers(follower_user_id, followed_user_id)
                VALUES (%s, %s)
                ON CONFLICT (follower_user_id, followed_user_id) DO NOTHING
            """, [uid, target])
    conn.commit()

    # -------------------------------------------------------------------
    # 6) Seed Tags
    # -------------------------------------------------------------------
    tag_list = ["arrays","strings","dp","graphs","trees","sorting","math"]
    for t in tag_list:
        cur.execute("""
            INSERT INTO Tags(name)
            VALUES (%s)
            ON CONFLICT (name) DO NOTHING
        """, [t])
    cur.execute("SELECT tag_id, name FROM Tags")
    tag_map = { name: tid for (tid, name) in cur.fetchall() }

    # -------------------------------------------------------------------
    # 7) Seed Problems + ProblemTags
    # -------------------------------------------------------------------
    problem_ids = []
    for _ in range(SEED_COUNT):
        title = faker.sentence(nb_words=4).rstrip('.')
        desc  = faker.paragraph(nb_sentences=3)
        diff  = faker.random_element(elements=('Easy','Medium','Hard'))
        cur.execute("""
            INSERT INTO Problems(title, description, difficulty)
            VALUES (%s, %s, %s)
            RETURNING problem_id
        """, [title, desc, diff])
        pid = cur.fetchone()[0]
        problem_ids.append(pid)

        # Привяжем 1–3 тега к каждой задаче
        chosen = faker.random_elements(elements=tag_list, length=faker.random_int(1,3), unique=True)
        for tname in chosen:
            cur.execute("""
                INSERT INTO ProblemTags(problem_id, tag_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, [pid, tag_map[tname]])

    conn.commit()

    # -------------------------------------------------------------------
    # 8) Seed TestCases & ProblemStatistics
    # -------------------------------------------------------------------
    for pid in problem_ids:
        # 2 тесткейса на задачу
        for _ in range(2):
            cur.execute("""
                INSERT INTO TestCases(problem_id, input_data, expected_output, is_hidden)
                VALUES (%s, %s, %s, %s)
            """, [
                pid,
                faker.text(max_nb_chars=50),
                faker.text(max_nb_chars=20),
                faker.boolean(chance_of_getting_true=30)
            ])
        # Статистика:
        total = faker.random_int(min=0, max=2000)
        good  = faker.random_int(min=0, max=total)
        cur.execute("""
            INSERT INTO ProblemStatistics(problem_id, total_submissions, successful_submissions)
            VALUES (%s, %s, %s)
            ON CONFLICT (problem_id) DO NOTHING
        """, [pid, total, good])
    conn.commit()

    # -------------------------------------------------------------------
    # 9) Seed Submissions & UserSolutions
    # -------------------------------------------------------------------
    submission_ids = []
    for _ in range(SEED_COUNT * 2):
        uid    = faker.random_element(elements=user_ids)
        pid    = faker.random_element(elements=problem_ids)
        lid    = faker.random_element(elements=all_language_ids)
        status = faker.random_element(elements=('Accepted','Wrong Answer','TLE','MLE','Runtime Error'))
        cur.execute("""
            INSERT INTO Submissions(
                user_id, problem_id, language_id, code, status, runtime, memory, submitted_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING submission_id
        """, [
            uid,
            pid,
            lid,
            faker.text(max_nb_chars=200),
            status,
            round(faker.random_number(digits=3)/100, 2),  # runtime
            round(faker.random_number(digits=3)/100, 2),  # memory
            faker.date_time_between(start_date='-30d', end_date='now')
        ])
        submission_ids.append(cur.fetchone()[0])

    solution_ids = []
    for _ in range(SEED_COUNT):
        uid = faker.random_element(elements=user_ids)
        pid = faker.random_element(elements=problem_ids)
        lid = faker.random_element(elements=all_language_ids)
        cur.execute("""
            INSERT INTO UserSolutions(
                user_id, problem_id, language_id, code, votes, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING solution_id
        """, [
            uid,
            pid,
            lid,
            faker.text(max_nb_chars=200),
            faker.random_int(0, 100),
            faker.date_time_between(start_date='-30d', end_date='now')
        ])
        solution_ids.append(cur.fetchone()[0])

    conn.commit()

    # -------------------------------------------------------------------
    # 10) Seed Discussions & DiscussionComments
    # -------------------------------------------------------------------
    discussion_ids = []
    for pid in problem_ids:
        # На каждую задачу от 0 до 2 обсуждений
        for _ in range(faker.random_int(0,2)):
            uid = faker.random_element(elements=user_ids)
            cur.execute("""
                INSERT INTO Discussions(
                    problem_id, user_id, title, content, upvotes, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING discussion_id
            """, [
                pid,
                uid,
                faker.sentence(nb_words=6).rstrip('.'),
                faker.paragraph(nb_sentences=2),
                faker.random_int(0, 50),
                faker.date_time_between(start_date='-30d', end_date='now')
            ])
            discussion_ids.append(cur.fetchone()[0])

    for did in discussion_ids:
        # В каждую дискуссию 0–3 комментариев
        for _ in range(faker.random_int(0,3)):
            uid = faker.random_element(elements=user_ids)
            cur.execute("""
                INSERT INTO DiscussionComments(
                    discussion_id, user_id, content, created_at
                ) VALUES (%s, %s, %s, %s)
            """, [
                did,
                uid,
                faker.sentence(nb_words=10),
                faker.date_time_between(start_date='-30d', end_date='now')
            ])

    conn.commit()
    cur.close()
    conn.close()
    print("[V2] Seeding complete.")
