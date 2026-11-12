<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Catalog;
use App\Warehouse\PerformanceCube;
use App\Warehouse\Scope;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;

class CareerDetailQuery
{
    public function __construct(
        private readonly Catalog $catalog,
        private readonly PerformanceCube $performance,
        private readonly SummaryQuery $summary,
        private readonly EnrollmentTrendQuery $trends,
        private readonly DropoutQuery $dropout,
        private readonly RiskQuery $risk,
    ) {}

    public function get(Scope $scope, array $career): array
    {
        $periodScope = $scope->withPeriod($scope->period ?? $this->catalog->currentPeriod()->code);

        return [
            'career' => $career,
            'summary' => $this->summary->get($periodScope),
            'trend' => $this->trends->get($scope, null)['total'],
            'modules' => $this->modules($scope->withPeriod(null)),
            'cohorts' => $this->dropout->byCohort($scope->withPeriod(null)),
            'risk' => $this->risk->segmentCounts($scope),
        ];
    }

    /** Failure rate per module across every graded period, in curriculum order. */
    private function modules(Scope $scope): Collection
    {
        $stats = $this->performance->slice($scope, ['module_code'])->get()->keyBy('module_code');

        return DB::connection('dw')->table('dw.dim_module as m')
            ->leftJoin('mining.bottleneck_module as b', 'b.module_key', '=', 'm.module_key')
            ->where('m.career_code', $scope->career)
            ->orderBy('m.curriculum_cycle')
            ->orderBy('m.module_code')
            ->get(['m.module_code', 'm.name', 'm.curriculum_cycle', 'm.credits', 'b.is_bottleneck', 'b.severity'])
            ->map(function ($module) use ($stats) {
                $row = $stats[$module->module_code] ?? null;

                return [
                    'code' => $module->module_code,
                    'name' => $module->name,
                    'curriculum_cycle' => (int) $module->curriculum_cycle,
                    'credits' => (int) $module->credits,
                    'graded' => (int) ($row->graded ?? 0),
                    'failed' => (int) ($row->failed ?? 0),
                    'failure_rate' => $row ? (float) $row->failure_rate : null,
                    'avg_grade' => $row ? (float) $row->avg_grade : null,
                    'is_bottleneck' => (bool) $module->is_bottleneck,
                    'severity' => $module->severity,
                ];
            });
    }
}
