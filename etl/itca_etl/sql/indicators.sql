CREATE TABLE IF NOT EXISTS olap.ind_cohort_dropout (
    cohort_time_key      smallint     NOT NULL REFERENCES dw.dim_time (time_key),
    career_key           smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    campus_modality_key  smallint     NOT NULL REFERENCES dw.dim_campus_modality (campus_modality_key),
    cohort_size          integer      NOT NULL,
    dropouts             integer      NOT NULL,
    graduates            integer      NOT NULL,
    active_students      integer      NOT NULL,
    dropout_rate         numeric(6,4) NOT NULL,
    PRIMARY KEY (cohort_time_key, career_key, campus_modality_key)
);

CREATE TABLE IF NOT EXISTS olap.ind_module_failure (
    module_key    integer      NOT NULL REFERENCES dw.dim_module (module_key),
    time_key      smallint     NOT NULL REFERENCES dw.dim_time (time_key),
    career_key    smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    graded        integer      NOT NULL,
    failed        integer      NOT NULL,
    failure_rate  numeric(6,4) NOT NULL,
    PRIMARY KEY (module_key, time_key)
);

CREATE TABLE IF NOT EXISTS olap.ind_enrollment_variation (
    time_key             smallint     NOT NULL REFERENCES dw.dim_time (time_key),
    career_key           smallint     NOT NULL REFERENCES dw.dim_career (career_key),
    campus_modality_key  smallint     NOT NULL REFERENCES dw.dim_campus_modality (campus_modality_key),
    enrolled             integer      NOT NULL,
    previous_enrolled    integer,
    variation_rate       numeric(8,4),
    PRIMARY KEY (time_key, career_key, campus_modality_key)
);
