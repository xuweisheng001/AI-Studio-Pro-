-- xTool AI Studio Pro 数据模型（生产用，切片阶段用内存存储）
CREATE TABLE IF NOT EXISTS projects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id text NOT NULL,
  status text NOT NULL,
  intent jsonb,
  plan jsonb,
  current_step int NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS checkpoints (
  project_id text PRIMARY KEY,
  state jsonb NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS material_rules (
  id bigserial PRIMARY KEY,
  machine_model text NOT NULL,
  material_id text NOT NULL,
  thickness numeric NOT NULL,
  power int NOT NULL,
  speed int NOT NULL,
  passes int NOT NULL,
  focus numeric NOT NULL,
  min_power int NOT NULL,
  max_power int NOT NULL,
  version text NOT NULL,
  UNIQUE (machine_model, material_id, thickness, version)
);

CREATE TABLE IF NOT EXISTS tool_invocations (
  id bigserial PRIMARY KEY,
  project_id uuid REFERENCES projects(id),
  tool text NOT NULL,
  request jsonb NOT NULL,
  response jsonb,
  idem_key text UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
  key text PRIMARY KEY,
  scope text NOT NULL,
  result jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS outbox (
  id bigserial PRIMARY KEY,
  topic text NOT NULL,
  payload jsonb NOT NULL,
  status text NOT NULL DEFAULT 'pending',
  attempts int NOT NULL DEFAULT 0,
  next_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_events (
  id bigserial PRIMARY KEY,
  project_id uuid,
  action text NOT NULL,
  detail jsonb NOT NULL,
  hash text NOT NULL,
  prev_hash text,
  created_at timestamptz NOT NULL DEFAULT now()
);
