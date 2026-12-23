
-- DA4 - MOVIEMATCH
-- Bổ sung giới tính cho tài khoản người dùng

ALTER TABLE da4.users
ADD COLUMN IF NOT EXISTS gender VARCHAR(10);

-- Chỉ chấp nhận nam hoặc nữ
ALTER TABLE da4.users
DROP CONSTRAINT IF EXISTS users_gender_check;

ALTER TABLE da4.users
ADD CONSTRAINT users_gender_check
CHECK (gender IS NULL OR gender IN ('male', 'female'));

-- Kiểm tra kết quả
SELECT user_id, username, gender
FROM da4.users
ORDER BY user_id;
