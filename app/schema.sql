CREATE TABLE users(id text PRIMARY KEY, credits int NOT NULL CHECK(credits>=0), reserved int NOT NULL DEFAULT 0 CHECK(reserved>=0));
CREATE TABLE jobs(id text PRIMARY KEY, user_id text NOT NULL REFERENCES users, idem text NOT NULL, product text NOT NULL,
  status text NOT NULL DEFAULT 'queued', updated timestamptz NOT NULL DEFAULT now(), UNIQUE(user_id, idem));
INSERT INTO users(id,credits) VALUES ('alice',1000),('bob',1000),('probe',10000000);
