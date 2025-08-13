-- add_referrals_and_coins.sql
-- Safe migration: adds columns if they don't exist yet

ALTER TABLE users
  ADD COLUMN IF NOT EXISTS referrer_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS referrals_count INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS coins INTEGER NOT NULL DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_users_referrer_id ON users(referrer_id);
