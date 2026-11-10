CREATE TABLE IF NOT EXISTS mining.student_risk_segment (
    student_key          integer      PRIMARY KEY REFERENCES dw.dim_student (student_key),
    career_key           smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    campus_modality_key  smallint     NOT NULL REFERENCES dw.dim_campus_modality (campus_modality_key),
    last_time_key        smallint     NOT NULL REFERENCES dw.dim_time (time_key),
    outcome              varchar(20)  NOT NULL,
    early_failures       smallint     NOT NULL,
    failed_first_two     smallint     NOT NULL,
    failed_modules       smallint     NOT NULL,
    withdrawals          smallint     NOT NULL,
    avg_grade            numeric(4,2),
    risk_segment         varchar(10)  NOT NULL CHECK (risk_segment IN ('low', 'medium', 'high')),
    rules_triggered      varchar(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS mining.early_failure_correlation (
    correlation_id      smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    career_key          smallint REFERENCES dw.dim_career (career_key),
    students            integer      NOT NULL,
    early_dropouts      integer      NOT NULL,
    early_retained      integer      NOT NULL,
    rest_dropouts       integer      NOT NULL,
    rest_retained       integer      NOT NULL,
    dropout_rate_early  numeric(6,4),
    dropout_rate_rest   numeric(6,4),
    phi                 numeric(6,4),
    lift                numeric(8,4),
    relative_risk       numeric(8,4),
    UNIQUE NULLS NOT DISTINCT (career_key)
);

CREATE TABLE IF NOT EXISTS mining.bottleneck_module (
    module_key                  integer      PRIMARY KEY REFERENCES dw.dim_module (module_key),
    career_key                  smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    graded                      integer      NOT NULL,
    failure_rate                numeric(6,4) NOT NULL,
    students_failed             integer      NOT NULL,
    dropout_after_failure_rate  numeric(6,4) NOT NULL,
    career_dropout_rate         numeric(6,4) NOT NULL,
    dropout_lift                numeric(8,4) NOT NULL,
    is_bottleneck               boolean      NOT NULL,
    severity                    varchar(10)  CHECK (severity IN ('medium', 'high'))
);
