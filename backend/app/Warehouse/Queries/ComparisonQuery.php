<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Catalog;
use App\Warehouse\EnrollmentCube;
use App\Warehouse\PerformanceCube;
use App\Warehouse\Scope;
use Illuminate\Support\Collection;

/**
 * Institutional ranking for direction. Enrollment uses the selected period; dropout (cohort based)
 * and failure rates use the full history so rankings are stable.
 */
class ComparisonQuery
{
    private const DIMENSIONS = [
        'campuses' => ['cube' => 'campus_code', 'cohort' => 'cm.campus_code', 'label' => 'cm.campus_name',
            'risk' => 'cm.campus_code', 'key' => 'campus'],
        'careers' => ['cube' => 'career_code', 'cohort' => 'c.career_code', 'label' => 'c.name',
            'risk' => 'c.career_code', 'key' => 'career'],
    ];

    public function __construct(
        private readonly Catalog $catalog,
        private readonly EnrollmentCube $enrollment,
        private readonly PerformanceCube $performance,
        private readonly DropoutQuery $dropout,
        private readonly RiskQuery $risk,
    ) {}

    public function get(Scope $scope): array
    {
        return collect(self::DIMENSIONS)->map(fn (array $dimension) => $this->rank($scope, $dimension))->all();
    }

    private function rank(Scope $scope, array $dimension): Collection
    {
        $history = $scope->withPeriod(null);
        $previous = $this->catalog->previousPeriod($scope->period);

        $current = $this->enrollment->slice($scope, [$dimension['cube']])->pluck('enrollments', $dimension['cube']);
        $prior = $previous
            ? $this->enrollment->slice($scope->withPeriod($previous->code), [$dimension['cube']])
                ->pluck('enrollments', $dimension['cube'])
            : collect();
        $failure = $this->performance->slice($history, [$dimension['cube']])->pluck('failure_rate', $dimension['cube']);
        $highRisk = $this->risk->highRiskBy($history, $dimension['risk']);

        return $this->dropout->grouped($history, $dimension['cohort'], $dimension['key'], $dimension['label'])
            ->map(function (array $row) use ($dimension, $current, $prior, $failure, $highRisk) {
                $code = $row[$dimension['key']];
                $enrollments = (int) ($current[$code] ?? 0);
                $before = isset($prior[$code]) ? (int) $prior[$code] : null;

                return [
                    $dimension['key'] => $code,
                    'label' => $row['label'],
                    'enrollments' => $enrollments,
                    'enrollment_variation_rate' => $before ? round(($enrollments - $before) / $before, 4) : null,
                    'cohort_size' => $row['cohort_size'],
                    'dropout_rate' => $row['dropout_rate'],
                    'failure_rate' => isset($failure[$code]) ? (float) $failure[$code] : null,
                    'high_risk_active_students' => $highRisk[$code] ?? 0,
                ];
            })
            ->sortByDesc('dropout_rate')
            ->values();
    }
}
