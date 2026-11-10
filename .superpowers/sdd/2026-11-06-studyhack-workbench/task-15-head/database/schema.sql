CREATE TABLE app.compare_quota (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  day text NOT NULL,
  slot integer NOT NULL,
  claimed_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (day, slot)
);
CREATE INDEX compare_quota_day_idx ON app.compare_quota (day);