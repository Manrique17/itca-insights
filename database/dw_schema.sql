BEGIN;

CREATE SCHEMA dw;
CREATE SCHEMA mart_enrollment;
CREATE SCHEMA mart_performance;
CREATE SCHEMA olap;
CREATE SCHEMA mining;
CREATE SCHEMA etl;

-- Conformed dimensions shared by both data marts (bus architecture).

CREATE TABLE dw.dim_time (
    time_key       smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    period_code    varchar(7) NOT NULL UNIQUE,
    year           smallint   NOT NULL,
    cycle_number   smallint   NOT NULL CHECK (cycle_number IN (1, 2)),
    sequence       smallint   NOT NULL UNIQUE,
    is_historical  boolean    NOT NULL
);

-- Pseudonymized: no names or student codes ever reach the warehouse.
CREATE TABLE dw.dim_student (
    student_key         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pseudo_id           char(64)    NOT NULL UNIQUE,
    cohort_period_code  varchar(7)  NOT NULL,
    gender              char(1)     NOT NULL CHECK (gender IN ('F', 'M')),
    age_band            varchar(10) NOT NULL,
    department          varchar(40) NOT NULL
);

CREATE TABLE dw.dim_career (
    career_key       smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    career_code      varchar(10)  NOT NULL UNIQUE,
    name             varchar(150) NOT NULL,
    level            varchar(20)  NOT NULL,
    duration_cycles  smallint     NOT NULL
);

CREATE TABLE dw.dim_campus_modality (
    campus_modality_key  smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    campus_code          varchar(10)  NOT NULL,
    campus_name          varchar(100) NOT NULL,
    city                 varchar(60)  NOT NULL,
    modality             varchar(20)  NOT NULL,
    shift                varchar(20)  NOT NULL,
    UNIQUE (campus_code, modality, shift)
);

CREATE TABLE dw.dim_module (
    module_key        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    module_code       varchar(12)  NOT NULL UNIQUE,
    name              varchar(150) NOT NULL,
    credits           smallint     NOT NULL,
    curriculum_cycle  smallint     NOT NULL,
    career_code       varchar(10)  NOT NULL
);

-- Enrollment data mart: one row per student-period.
CREATE TABLE mart_enrollment.fact_enrollment (
    student_key          integer      NOT NULL REFERENCES dw.dim_student (student_key),
    time_key             smallint     NOT NULL REFERENCES dw.dim_time (time_key),
    career_key           smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    campus_modality_key  smallint     NOT NULL REFERENCES dw.dim_campus_modality (campus_modality_key),
    enrolled_modules     smallint     NOT NULL,
    passed_modules       smallint     NOT NULL,
    failed_modules       smallint     NOT NULL,
    avg_grade            numeric(4,2),
    is_withdrawn         boolean      NOT NULL,
    is_reinstatement     boolean      NOT NULL,
    is_dropout_point     boolean      NOT NULL,
    enrollment_count     smallint     NOT NULL DEFAULT 1,
    PRIMARY KEY (student_key, time_key)
);

-- Performance data mart: one row per graded module enrollment.
CREATE TABLE mart_performance.fact_performance (
    student_key          integer      NOT NULL REFERENCES dw.dim_student (student_key),
    time_key             smallint     NOT NULL REFERENCES dw.dim_time (time_key),
    career_key           smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    campus_modality_key  smallint     NOT NULL REFERENCES dw.dim_campus_modality (campus_modality_key),
    module_key           integer      NOT NULL REFERENCES dw.dim_module (module_key),
    final_grade          numeric(4,2) NOT NULL,
    is_passed            boolean      NOT NULL,
    is_failed            boolean      NOT NULL,
    attempt_number       smallint     NOT NULL,
    PRIMARY KEY (student_key, time_key, module_key)
);

CREATE INDEX idx_fact_enrollment_time ON mart_enrollment.fact_enrollment (time_key);
CREATE INDEX idx_fact_enrollment_career ON mart_enrollment.fact_enrollment (career_key);
CREATE INDEX idx_fact_enrollment_campus_modality ON mart_enrollment.fact_enrollment (campus_modality_key);

CREATE INDEX idx_fact_performance_time ON mart_performance.fact_performance (time_key);
CREATE INDEX idx_fact_performance_career ON mart_performance.fact_performance (career_key);
CREATE INDEX idx_fact_performance_campus_modality ON mart_performance.fact_performance (campus_modality_key);
CREATE INDEX idx_fact_performance_module ON mart_performance.fact_performance (module_key);

CREATE TABLE etl.run_log (
    run_id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at     timestamptz NOT NULL DEFAULT now(),
    finished_at    timestamptz,
    status         varchar(10) NOT NULL DEFAULT 'running'
                   CHECK (status IN ('running', 'success', 'failed')),
    rows_loaded    jsonb,
    error_message  text
);

GRANT USAGE ON SCHEMA dw, mart_enrollment, mart_performance, olap, mining, etl TO dw_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA dw, mart_enrollment, mart_performance, olap, mining, etl TO dw_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA dw, mart_enrollment, mart_performance, olap, mining, etl
    GRANT SELECT ON TABLES TO dw_reader;

COMMIT;
