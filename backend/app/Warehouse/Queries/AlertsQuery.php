<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Scope;
use Illuminate\Support\Facades\DB;

class AlertsQuery
{
    public function __construct(private readonly RiskQuery $risk) {}

    public function get(Scope $scope): array
    {
        return [
            'bottlenecks' => $this->bottlenecks($scope),
            'risk' => [
                'segments' => $this->risk->segmentCounts($scope),
                'top_rules' => $this->risk->topRules($scope),
            ],
            'correlation' => $this->correlation($scope),
        ];
    }

    private function bottlenecks(Scope $scope): array
    {
        return DB::connection('dw')->table('mining.bottleneck_module as b')
            ->join('dw.dim_module as m', 'm.module_key', '=', 'b.module_key')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'b.career_key')
            ->where('b.is_bottleneck', true)
            ->when($scope->career, fn ($q, $v) => $q->where('c.career_code', $v))
            ->orderByRaw("CASE b.severity WHEN 'high' THEN 0 ELSE 1 END")
            ->orderByDesc('b.dropout_lift')
            ->get([
                'm.module_code', 'm.name', 'm.curriculum_cycle', 'c.career_code', 'c.name as career_name',
                'b.failure_rate', 'b.dropout_after_failure_rate', 'b.career_dropout_rate', 'b.dropout_lift',
                'b.students_failed', 'b.severity',
            ])
            ->map(fn ($row) => [
                'module' => $row->module_code,
                'module_name' => $row->name,
                'curriculum_cycle' => (int) $row->curriculum_cycle,
                'career' => $row->career_code,
                'career_name' => $row->career_name,
                'failure_rate' => (float) $row->failure_rate,
                'dropout_after_failure_rate' => (float) $row->dropout_after_failure_rate,
                'career_dropout_rate' => (float) $row->career_dropout_rate,
                'dropout_lift' => (float) $row->dropout_lift,
                'students_failed' => (int) $row->students_failed,
                'severity' => $row->severity,
            ])
            ->all();
    }

    /** Correlation is computed per career by the ETL; campus-level scopes use their career's row. */
    private function correlation(Scope $scope): ?array
    {
        $row = DB::connection('dw')->table('mining.early_failure_correlation as e')
            ->leftJoin('dw.dim_career as c', 'c.career_key', '=', 'e.career_key')
            ->when($scope->career,
                fn ($q, $v) => $q->where('c.career_code', $v),
                fn ($q) => $q->whereNull('e.career_key'))
            ->first(['c.career_code', 'e.*']);

        return $row ? [
            'career' => $row->career_code,
            'students' => (int) $row->students,
            'early_dropouts' => (int) $row->early_dropouts,
            'early_retained' => (int) $row->early_retained,
            'rest_dropouts' => (int) $row->rest_dropouts,
            'rest_retained' => (int) $row->rest_retained,
            'dropout_rate_early' => (float) $row->dropout_rate_early,
            'dropout_rate_rest' => (float) $row->dropout_rate_rest,
            'phi' => (float) $row->phi,
            'lift' => (float) $row->lift,
            'relative_risk' => (float) $row->relative_risk,
        ] : null;
    }
}
