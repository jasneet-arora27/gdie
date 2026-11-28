-- Output of notebook 03 (model development): every tuned candidate and which one was selected.
-- Notebook 04 reads the selected row.
CREATE TABLE IF NOT EXISTS ml_model_selection (
    selection_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    model_name VARCHAR(40) NOT NULL,
    feature_set VARCHAR(20) NOT NULL,
    params JSONB NOT NULL,
    cv_mae DOUBLE PRECISION,           -- year-based cross-validation on the train split
    validation_mae DOUBLE PRECISION,   -- the validation split (target years 2013-2015)
    is_selected BOOLEAN NOT NULL DEFAULT FALSE
);
