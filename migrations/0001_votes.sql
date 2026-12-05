-- Un voto per (domanda, votante): +1 utile, -1 non utile / esclusa.
-- `voter` è un UUID anonimo generato dal browser, non identifica nessuno.
CREATE TABLE IF NOT EXISTS votes (
  qid   TEXT    NOT NULL,
  voter TEXT    NOT NULL,
  v     INTEGER NOT NULL CHECK (v IN (-1, 1)),
  ts    INTEGER NOT NULL,
  PRIMARY KEY (qid, voter)
);
CREATE INDEX IF NOT EXISTS votes_voter ON votes (voter);
