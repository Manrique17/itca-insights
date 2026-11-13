<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Catalog;
use App\Warehouse\EnrollmentCube;
use App\Warehouse\Scope;
use Illuminate\Database\Query\Builder;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;

class DropoutQuery
{
    public function __construct(
        private readonly Catalog $catalog,
        private readonly EnrollmentCube $cube,
    ) {}

    public function get(Scope $scope): array
    {
        $scope = $scope->withPeriod(null);

        return [
            'by_period' => $this->byPeriod($scope),
            'by_cohort' => $this->byCohort($scope),
            'by_shift' => $this->grouped($scope, 'cm.shift', 'shift'),
            'by_career' => $this->grouped($scope, 'c.career_code', 'career', 'c.name'),
        ];
    }

    private function byPeriod(Scope $scope): Collection
    {
        $rows = $this->cube->slice($scope, ['period_code'])->get()->keyBy('period_code');

        return $this->catalog->periods()->map(function ($period) use ($rows) {
            $row = $rows[$period->code] ?? null;
            $known = $period->dropout_determinable && $row;

            return [
                'period' => $period->code,
                'enrollments' => (int) ($row->enrollments ?? 0),
                'dropouts' => $known ? (int) $row->dropouts : null,
                'dropout_rate' => $known ? (float) $row->dropout_rate : null,
            ];
        })->values();
    }

    /** Cohort indicators computed by the ETL (olap.ind_cohort_dropout), re-aggregated to the scope. */
    private function cohorts(Scope $scope): Builder
    {
        return DB::connection('dw')->table('olap.ind_cohort_dropout as i')
            ->join('dw.dim_time as t', 't.time_key', '=', 'i.cohort_time_key')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'i.career_key')
            ->join('dw.dim_campus_modality as cm', 'cm.campus_modality_key', '=', 'i.campus_modality_key')
            ->when($scope->career, fn ($q, $v) => $q->where('c.career_code', $v))
            ->when($scope->campus, fn ($q, $v) => $q->where('cm.campus_code', $v))
            ->when($scope->modality, fn ($q, $v) => $q->where('cm.modality', $v))
            ->when($scope->shift, fn ($q, $v) => $q->where('cm.shift', $v))
            ->selectRaw('sum(i.cohort_size) AS cohort_size, sum(i.dropouts) AS dropouts, '
                .'sum(i.graduates) AS graduates, sum(i.active_students) AS active_students');
    }

    /** Cohorts admitted in the last two periods cannot show dropout yet, so their rate is null. */
    public function byCohort(Scope $scope): Collection
    {
        return $this->cohorts($scope)
            ->addSelect('t.period_code', 't.sequence')
            ->groupBy('t.period_code', 't.sequence')
            ->orderBy('t.sequence')
            ->get()
            ->map(function ($row) {
                $rates = $this->rates($row);
                if (! $this->catalog->period($row->period_code)->dropout_determinable) {
                    $rates['dropouts'] = null;
                    $rates['dropout_rate'] = null;
                }

                return ['cohort' => $row->period_code, ...$rates];
            });
    }

    public function grouped(Scope $scope, string $column, string $key, ?string $labelColumn = null): Collection
    {
        $query = $this->cohorts($scope)->addSelect("$column AS code")->groupBy($column)->orderBy($column);
        if ($labelColumn) {
            $query->addSelect("$labelColumn AS label")->groupBy($labelColumn);
        }

        return $query->get()->map(fn ($row) => array_filter([
            $key => $row->code,
            'label' => $row->label ?? null,
            ...$this->rates($row),
        ], fn ($value) => $value !== null));
    }

    private function rates(object $row): array
    {
        $size = (int) $row->cohort_size;

        return [
            'cohort_size' => $size,
            'dropouts' => (int) $row->dropouts,
            'graduates' => (int) $row->graduates,
            'active_students' => (int) $row->active_students,
            'dropout_rate' => $size ? round($row->dropouts / $size, 4) : 0.0,
        ];
    }
}
