-- grouping_id is a bitmask from GROUPING(): a 1 bit means that dimension is rolled up ("all").
-- Bit order (most significant first): career, period, campus, modality, shift.
CREATE MATERIALIZED VIEW IF NOT EXISTS olap.cube_enrollment AS
SELECT
    GROUPING(c.career_code, t.period_code, cm.campus_code, cm.modality, cm.shift) AS grouping_id,
    c.career_code,
    t.period_code,
    cm.campus_code,
    cm.modality,
    cm.shift,
    sum(f.enrollment_count)                    AS enrollments,
    count(DISTINCT f.student_key)              AS students,
    sum(f.is_withdrawn::int)                   AS withdrawals,
    sum(f.is_reinstatement::int)               AS reinstatements,
    sum(f.is_dropout_point::int)               AS dropouts,
    sum(f.passed_modules)                      AS passed_modules,
    sum(f.failed_modules)                      AS failed_modules,
    round(avg(f.avg_grade), 2)                 AS avg_grade,
    round(sum(f.is_dropout_point::int)::numeric / sum(f.enrollment_count), 4) AS dropout_rate
FROM mart_enrollment.fact_enrollment f
JOIN dw.dim_career c ON c.career_key = f.career_key
JOIN dw.dim_time t ON t.time_key = f.time_key
JOIN dw.dim_campus_modality cm ON cm.campus_modality_key = f.campus_modality_key
GROUP BY CUBE (c.career_code, t.period_code, cm.campus_code, cm.modality, cm.shift)
WITH NO DATA;

-- Modules belong to a single career, so they roll up inside career (ROLLUP) while the
-- remaining dimensions are fully crossed (CUBE).
-- Bit order: career, module, period, campus, modality, shift.
CREATE MATERIALIZED VIEW IF NOT EXISTS olap.cube_performance AS
SELECT
    GROUPING(c.career_code, m.module_code, t.period_code, cm.campus_code, cm.modality, cm.shift) AS grouping_id,
    c.career_code,
    m.module_code,
    t.period_code,
    cm.campus_code,
    cm.modality,
    cm.shift,
    count(*)                                    AS graded,
    sum(f.is_passed::int)                       AS passed,
    sum(f.is_failed::int)                       AS failed,
    round(avg(f.final_grade), 2)                AS avg_grade,
    round(sum(f.is_failed::int)::numeric / count(*), 4) AS failure_rate
FROM mart_performance.fact_performance f
JOIN dw.dim_career c ON c.career_key = f.career_key
JOIN dw.dim_module m ON m.module_key = f.module_key
JOIN dw.dim_time t ON t.time_key = f.time_key
JOIN dw.dim_campus_modality cm ON cm.campus_modality_key = f.campus_modality_key
GROUP BY ROLLUP (c.career_code, m.module_code), CUBE (t.period_code, cm.campus_code, cm.modality, cm.shift)
WITH NO DATA;

CREATE INDEX IF NOT EXISTS idx_cube_enrollment_slice
    ON olap.cube_enrollment (grouping_id, career_code, period_code);
CREATE INDEX IF NOT EXISTS idx_cube_performance_slice
    ON olap.cube_performance (grouping_id, career_code, module_code, period_code);
