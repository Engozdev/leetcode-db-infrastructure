import os
import sys
import time
import psycopg2
from faker import Faker
from random import randint

def run():
    # 1) Если не dev‑окружение – сразу выходим
    APP_ENV = os.getenv("APP_ENV", "prod")
    if APP_ENV != "dev":
        print(f"[V1] ENV={APP_ENV}, skipping V1 seeds.")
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

    # 3) Ждём, пока Postgres ответит pg_isready
    def wait_for_db(retries=10, delay=2):
        for _ in range(retries):
            try:
                conn = psycopg2.connect(**DB_PARAMS)
                conn.close()
                return
            except Exception as e:
                print(f"[V1] DB not ready ({e}), retrying in {delay}s...")
                time.sleep(delay)
        print("[V1] Cannot connect to DB, exiting.")
        sys.exit(1)

    wait_for_db()

    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # 4) Seed Roles
    # -------------------------------------------------------------------
    roles = ["admin", "moderator", "user"]
    for r in roles:
        cur.execute("""
            INSERT INTO Roles(name)
            VALUES (%s)
            ON CONFLICT (name) DO NOTHING
        """, [r])
    # Сохраним role_map на будущее (если понадобится)
    cur.execute("SELECT role_id, name FROM Roles")
    role_map = { name: rid for (rid, name) in cur.fetchall() }

    # -------------------------------------------------------------------
    # 5) Seed Languages
    # -------------------------------------------------------------------
    languages = ["C#", "Java", "Python", "JavaScript", "Go", "Ruby"]
    for lang in languages:
        cur.execute("""
            INSERT INTO Languages(name)
            VALUES (%s)
            ON CONFLICT (name) DO NOTHING
        """, [lang])
    # Сохраним словарь {language_name → language_id}
    cur.execute("SELECT language_id, name FROM Languages")
    lang_map = { name: lid for (lid, name) in cur.fetchall() }

    # -------------------------------------------------------------------
    # 6) Seed Companies
    # -------------------------------------------------------------------
    company_ids = []
    for _ in range(max(1, SEED_COUNT // 10)):
        company_name = faker.unique.company()
        company_desc = faker.catch_phrase()
        cur.execute("""
            INSERT INTO Companies(name, description)
            VALUES (%s, %s)
            ON CONFLICT (name) DO NOTHING
            RETURNING company_id
        """, [company_name, company_desc])
        row = cur.fetchone()
        if row:
            company_ids.append(row[0])

    # Если какие компании были ДО этого – просто дополняем список всеми текущими ID:
    cur.execute("SELECT company_id FROM Companies")
    company_ids = [r[0] for r in cur.fetchall()]

    conn.commit()

    # -------------------------------------------------------------------
    # 7) Seed Users + UserProfiles
    # -------------------------------------------------------------------
    user_ids = []
    for _ in range(SEED_COUNT):
        email = str(randint(1, 10000000)) + faker.unique.email()
        pwd   = faker.password(length=12)
        last_login = faker.date_time_between(start_date='-30d', end_date='now')
        cur.execute("""
            INSERT INTO Users(email, password_hash, last_login)
            VALUES (%s, %s, %s)
            RETURNING user_id
        """, [email, pwd, last_login])
        uid = cur.fetchone()[0]
        user_ids.append(uid)

        # У ~50% пользователей создаём профиль
        if faker.boolean(chance_of_getting_true=50):
            avatar = faker.image_url()
            bio    = faker.text(max_nb_chars=200)
            link   = faker.url()
            cur.execute("""
                INSERT INTO UserProfiles(user_id, avatar_url, bio, links)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id) DO NOTHING
            """, [uid, avatar, bio, link])

    conn.commit()

    cur.close()
    conn.close()
    print("[V1] Seeding complete.")
