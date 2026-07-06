-- Для запроса problems_with_tags (JOIN по problem_id и tag_id)
CREATE INDEX IF NOT EXISTS idx_problemtags_problem_id ON ProblemTags(problem_id);
CREATE INDEX IF NOT EXISTS idx_problemtags_tag_id ON ProblemTags(tag_id);

-- Для запроса user_submission_stats (JOIN по user_id + фильтр status)
CREATE INDEX IF NOT EXISTS idx_submissions_user_id ON Submissions(user_id);
CREATE INDEX IF NOT EXISTS idx_submissions_status ON Submissions(status) 
  WHERE status = 'Accepted'; -- Частичный индекс для статуса

-- Для запроса discussions_with_comments (JOIN по discussion_id)
CREATE INDEX IF NOT EXISTS idx_discussioncomments_discussion_id ON DiscussionComments(discussion_id);

-- Для запроса most_popular_problems (подзапрос с COUNT)
CREATE INDEX IF NOT EXISTS idx_submissions_problem_id ON Submissions(problem_id);

-- Для запроса user_language_efficiency (JOIN по language_id + сортировка)
CREATE INDEX IF NOT EXISTS idx_submissions_language_id ON Submissions(language_id);
CREATE INDEX IF NOT EXISTS idx_submissions_runtime_memory ON Submissions(runtime, memory);

-- Для запросов с сортировкой по времени
CREATE INDEX IF NOT EXISTS idx_discussions_created_at ON Discussions(created_at);
CREATE INDEX IF NOT EXISTS idx_submissions_submitted_at ON Submissions(submitted_at);

-- Для фильтрации по сложности
CREATE INDEX IF NOT EXISTS idx_problems_difficulty ON Problems(difficulty);

-- Составные индексы для часто используемых комбинаций
CREATE INDEX IF NOT EXISTS idx_problems_difficulty_title ON Problems(difficulty, title);
CREATE INDEX IF NOT EXISTS idx_users_email_password ON Users(email, password_hash); -- Для аутентификации