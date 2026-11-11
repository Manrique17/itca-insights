<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Catalog;
use App\Warehouse\EnrollmentCube;
use App\Warehouse\PerformanceCube;
use App\Warehouse\Scope;
use Illuminate\Support\Facades\DB;

class SummaryQuery
{
    public function __construct(
        private readonly Catalog $catalog,
        private readonly EnrollmentCube $enrollment,
        private readonly PerformanceCube $performance,
        private readonly RiskQuery $risk,
    ) {}

    public function get(Scope $scope): array
    {
        $period = $this->catalog->period($scope->period);
        $previous = $this->catalog->previousPeriod($period->code);

        $current = $this->enrollment->slice($scope)->first();
        $prior = $previous ? $this->enrollment->slice($scope->withPeriod($previous->code))->first() : null;
        $graded = $this->performance->slice($scope)->first();

        $enrollments = (int) ($current->enrollments ?? 0);
        $previousEnrollments = $prior ? (int) $prior->enrollments : null;

        return [
            'period' => $period,
            'enrollments' => $enrollments,
            'students' => (int) ($current->students ?? 0),
            'previous_enrollments' => $previousEnrollments,
            'enrollment_variation_rate' => $previousEnrollments
                ? round(($enrollments - $previousEnrollments) / $previousEnrollments, 4) : null,
            'withdrawals' => (int) ($current->withdrawals ?? 0),
            'reinstatements' => (int) ($current->reinstatements ?? 0),
            'dropouts' => $period->dropout_determinable ? (int) ($current->dropouts ?? 0) : null,
            'dropout_rate' => $period->dropout_determinable && $current ? (float) $current->dropout_rate : null,
            'failure_rate' => $graded ? (float) $graded->failure_rate : null,
            'avg_grade' => $graded ? (float) $graded->avg_grade : null,
            'high_risk_active_students' => $this->risk->highRiskCount($scope),
            'bottleneck_modules' => $this->bottleneckModules($scope),
        ];
    }

    private function bottleneckModules(Scope $scope): int
    {
        return DB::connection('dw')->table('mining.bottleneck_module as b')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'b.career_key')
            ->where('b.is_bottleneck', true)
            ->when($scope->career, fn ($q, $v) => $q->where('c.career_code', $v))
            ->count();
    }
}
