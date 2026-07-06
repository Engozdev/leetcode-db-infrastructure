QUERIES = {
    # 1. Получение задач с тегами (INNER JOIN)
    "problems_with_tags": """
        SELECT p.problem_id, p.title, p.difficulty, 
               ARRAY_AGG(t.name) AS tags
        FROM Problems p
        JOIN ProblemTags pt ON p.problem_id = pt.problem_id
        JOIN Tags t ON pt.tag_id = t.tag_id
        GROUP BY p.problem_id
        ORDER BY p.problem_id
        LIMIT 10;
    """,
    
    # 2. Статистика решений пользователя (LEFT JOIN + агрегация)
    "user_submission_stats": """
        SELECT u.user_id, u.email,
               COUNT(s.submission_id) AS total_submissions,
               SUM(CASE WHEN s.status = 'Accepted' THEN 1 ELSE 0 END) AS accepted_count
        FROM Users u
        LEFT JOIN Submissions s ON u.user_id = s.user_id
        GROUP BY u.user_id
        ORDER BY accepted_count DESC
        LIMIT 5;
    """,
    
    # 3. Обсуждения с комментариями (двойной JOIN)
    "discussions_with_comments": """
        SELECT d.discussion_id, d.title, 
               u.email AS author,
               COUNT(dc.comment_id) AS comment_count
        FROM Discussions d
        JOIN Users u ON d.user_id = u.user_id
        LEFT JOIN DiscussionComments dc ON d.discussion_id = dc.discussion_id
        GROUP BY d.discussion_id, u.email
        ORDER BY comment_count DESC
        LIMIT 5;
    """,
    
    # 4. Самые популярные задачи (коррелированный подзапрос)
    "most_popular_problems": """
        SELECT p.problem_id, p.title, 
               (SELECT COUNT(*) 
                FROM Submissions s 
                WHERE s.problem_id = p.problem_id) AS submission_count
        FROM Problems p
        ORDER BY submission_count DESC
        LIMIT 10;
    """,
    
    # 5. Контесты с задачами (CTE + оконные функции)
    "contests_with_problems": """
        WITH ContestDetails AS (
            SELECT c.contest_id, c.name, 
                   p.title AS problem_title,
                   ROW_NUMBER() OVER (
                       PARTITION BY c.contest_id 
                       ORDER BY cp.display_order
                   ) AS problem_order
            FROM Contests c
            JOIN ContestProblems cp ON c.contest_id = cp.contest_id
            JOIN Problems p ON cp.problem_id = p.problem_id
        )
        SELECT contest_id, name, 
               STRING_AGG(problem_title, ', ' ORDER BY problem_order) AS problems
        FROM ContestDetails
        GROUP BY contest_id, name
        LIMIT 5;
    """,
    
    # 6. Эффективность пользователя по языкам (сложный JOIN)
    "user_language_efficiency": """
        SELECT u.user_id, u.email, l.name AS language,
               AVG(s.runtime) AS avg_runtime,
               AVG(s.memory) AS avg_memory,
               COUNT(*) FILTER (WHERE s.status = 'Accepted') * 100.0 / COUNT(*) AS success_rate
        FROM Users u
        JOIN Submissions s ON u.user_id = s.user_id
        JOIN Languages l ON s.language_id = l.language_id
        GROUP BY u.user_id, u.email, l.name
        HAVING COUNT(*) > 5
        ORDER BY success_rate DESC, avg_runtime
        LIMIT 10;
    """
}