BEGIN;

CREATE TABLE campus (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code        varchar(10)  NOT NULL UNIQUE,
    name        varchar(100) NOT NULL,
    city        varchar(60)  NOT NULL,
    created_at  timestamptz  NOT NULL DEFAULT now()
);

CREATE TABLE career (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code             varchar(10)  NOT NULL UNIQUE,
    name             varchar(150) NOT NULL,
    level            varchar(20)  NOT NULL CHECK (level IN ('technician', 'engineering')),
    duration_cycles  smallint     NOT NULL CHECK (duration_cycles IN (4, 10)),
    created_at       timestamptz  NOT NULL DEFAULT now()
);

CREATE TABLE career_offering (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    career_id   bigint      NOT NULL REFERENCES career (id),
    campus_id   bigint      NOT NULL REFERENCES campus (id),
    modality    varchar(20) NOT NULL CHECK (modality IN ('in_person', 'virtual', 'blended')),
    shift       varchar(20) NOT NULL CHECK (shift IN ('morning', 'afternoon', 'evening', 'weekend')),
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (career_id, campus_id, modality, shift)
);

CREATE TABLE academic_period (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code          varchar(7)  NOT NULL UNIQUE,
    year          smallint    NOT NULL,
    cycle_number  smallint    NOT NULL CHECK (cycle_number IN (1, 2)),
    sequence      smallint    NOT NULL UNIQUE,
    start_date    date        NOT NULL,
    end_date      date        NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),
    UNIQUE (year, cycle_number),
    CONSTRAINT chk_academic_period_dates CHECK (end_date > start_date)
);

CREATE TABLE module (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code              varchar(12)  NOT NULL UNIQUE,
    name              varchar(150) NOT NULL,
    credits           smallint     NOT NULL CHECK (credits > 0),
    career_id         bigint       NOT NULL REFERENCES career (id),
    curriculum_cycle  smallint     NOT NULL CHECK (curriculum_cycle BETWEEN 1 AND 10),
    created_at        timestamptz  NOT NULL DEFAULT now()
);

CREATE TABLE student (
    id                   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_code         varchar(10)  NOT NULL UNIQUE,
    first_name           varchar(80)  NOT NULL,
    last_name            varchar(80)  NOT NULL,
    gender               char(1)      NOT NULL CHECK (gender IN ('F', 'M')),
    birth_date           date         NOT NULL,
    department           varchar(40)  NOT NULL,
    municipality         varchar(60)  NOT NULL,
    career_id            bigint       NOT NULL REFERENCES career (id),
    admission_period_id  bigint       NOT NULL REFERENCES academic_period (id),
    status               varchar(20)  NOT NULL DEFAULT 'active'
                         CHECK (status IN ('active', 'withdrawn', 'graduated', 'dropped_out')),
    created_at           timestamptz  NOT NULL DEFAULT now()
);

CREATE TABLE enrollment (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id         bigint       NOT NULL REFERENCES student (id),
    period_id          bigint       NOT NULL REFERENCES academic_period (id),
    offering_id        bigint       NOT NULL REFERENCES career_offering (id),
    enrollment_date    date         NOT NULL,
    status             varchar(20)  NOT NULL DEFAULT 'enrolled'
                       CHECK (status IN ('enrolled', 'withdrawn', 'completed')),
    is_reinstatement   boolean      NOT NULL DEFAULT false,
    withdrawal_date    date,
    withdrawal_reason  varchar(150),
    created_at         timestamptz  NOT NULL DEFAULT now(),
    UNIQUE (student_id, period_id),
    CONSTRAINT chk_enrollment_withdrawal_date CHECK ((status = 'withdrawn') = (withdrawal_date IS NOT NULL)),
    CONSTRAINT chk_enrollment_withdrawal_order CHECK (withdrawal_date IS NULL OR withdrawal_date >= enrollment_date)
);

CREATE TABLE student_module (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    enrollment_id   bigint       NOT NULL REFERENCES enrollment (id) ON DELETE CASCADE,
    module_id       bigint       NOT NULL REFERENCES module (id),
    final_grade     numeric(4,2) CHECK (final_grade BETWEEN 0 AND 10),
    status          varchar(20)  NOT NULL DEFAULT 'in_progress'
                    CHECK (status IN ('passed', 'failed', 'withdrawn', 'in_progress')),
    attempt_number  smallint     NOT NULL DEFAULT 1 CHECK (attempt_number >= 1),
    created_at      timestamptz  NOT NULL DEFAULT now(),
    UNIQUE (enrollment_id, module_id),
    CONSTRAINT chk_student_module_grade_presence CHECK ((final_grade IS NULL) = (status IN ('withdrawn', 'in_progress'))),
    CONSTRAINT chk_student_module_passed_grade CHECK (status <> 'passed' OR final_grade >= 6.0),
    CONSTRAINT chk_student_module_failed_grade CHECK (status <> 'failed' OR final_grade < 6.0)
);

CREATE INDEX idx_career_offering_career ON career_offering (career_id);
CREATE INDEX idx_career_offering_campus ON career_offering (campus_id);
CREATE INDEX idx_module_career ON module (career_id, curriculum_cycle);
CREATE INDEX idx_student_career ON student (career_id);
CREATE INDEX idx_student_admission_period ON student (admission_period_id);
CREATE INDEX idx_enrollment_period ON enrollment (period_id);
CREATE INDEX idx_enrollment_offering ON enrollment (offering_id);
CREATE INDEX idx_student_module_module ON student_module (module_id);

COMMIT;
