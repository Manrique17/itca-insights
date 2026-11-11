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
            'high_risk_active_students' => $this->highRiskActiveStudents($scope),
            'bottleneck_modules' => $this->bottleneckModules($scope),
        ];
    }

    private function highRiskActiveStudents(Scope $scope): int
    {
        return DB::connection('dw')->table('mining.student_risk_segment as r')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'r.career_key')
            ->join('dw.dim_campus_modality as cm', 'cm.campus_modality_key', '=', 'r.campus_modality_key')
            ->where('r.outcome', 'active')
            ->where('r.risk_segment', 'high')
            ->when($scope->career, fn ($q, $v) => $q->where('c.career_code', $v))
            ->when($scope->campus, fn ($q, $v) => $q->where('cm.campus_code', $v))
            ->when($scope->modality, fn ($q, $v) => $q->where('cm.modality', $v))
            ->when($scope->shift, fn ($q, $v) => $q->where('cm.shift', $v))
            ->count();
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
