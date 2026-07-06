import os
import time
import random
import psycopg2
from dotenv import load_dotenv
from queries import QUERIES

# Загрузка переменных окружения
load_dotenv()

class DatabaseSimulator:
    def __init__(self):
        self.conn = psycopg2.connect(
            dbname=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD"),
            host=os.getenv("POSTGRES_HOST"),
            port=os.getenv("POSTGRES_PORT")
        )
        self.cur = self.conn.cursor()
        

    
    def execute_query(self, query_name):
        """Выполнение запроса и замер времени"""
        if query_name not in QUERIES:
            print(f"Query '{query_name}' not found!")
            return
        
        start_time = time.time()
        self.cur.execute(QUERIES[query_name])
        result = self.cur.fetchall()
        duration = time.time() - start_time
        
        # Выводим информацию о запросе
        print(f"\n[Query: {query_name}]")
        print(f"Time: {duration:.4f}s | Rows: {len(result)}")
        print("-" * 50)
        
        # Выводим первые 2 строки для демонстрации
        for i, row in enumerate(result[:2]):
            print(f"Row {i+1}: {row}")
        
        return duration
    
    def simulate_workload(self, interval=5, duration=60):
        """Имитация нагрузки на БД"""
        print("Starting database simulation...")
        start_time = time.time()
        query_names = list(QUERIES.keys())
        
        while time.time() - start_time < duration:
            # Выбираем случайный запрос
            query_name = random.choice(query_names)
            
            try:
                self.execute_query(query_name)
                time.sleep(interval)
            except psycopg2.Error as e:
                print(f"Database error: {e}")
                time.sleep(2)
    
    def close(self):
        self.cur.close()
        self.conn.close()

if __name__ == "__main__":
    simulator = DatabaseSimulator()
    
    try:
        # Запускаем симуляцию на 1 минуту с интервалом 3 сек
        simulator.simulate_workload(interval=3, duration=60)
    except KeyboardInterrupt:
        print("\nSimulation stopped by user")
    finally:
        simulator.close()