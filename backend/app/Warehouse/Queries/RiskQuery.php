<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Scope;
use Illuminate\Database\Query\Builder;
use Illuminate\Support\Facades\DB;

class RiskQuery
{
    public const SEGMENTS = ['high', 'medium', 'low'];

    /** Currently active students (enrolled in the latest period) within the scope. */
    public function activeStudents(Scope $scope): Builder
    {
        return DB::connection('dw')->table('mining.student_risk_segment as r')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'r.career_key')
            ->join('dw.dim_campus_modality as cm', 'cm.campus_modality_key', '=', 'r.campus_modality_key')
            ->where('r.outcome', 'active')
            ->when($scope->career, fn ($q, $v) => $q->where('c.career_code', $v))
            ->when($scope->campus, fn ($q, $v) => $q->where('cm.campus_code', $v))
            ->when($scope->modality, fn ($q, $v) => $q->where('cm.modality', $v))
            ->when($scope->shift, fn ($q, $v) => $q->where('cm.shift', $v));
    }

    public function highRiskCount(Scope $scope): int
    {
        return $this->activeStudents($scope)->where('r.risk_segment', 'high')->count();
    }

    /** @return array<string, int> */
    public function highRiskBy(Scope $scope, string $column): array
    {
        return $this->activeStudents($scope)->where('r.risk_segment', 'high')
            ->groupBy($column)
            ->selectRaw("$column AS code, count(*) AS students")
            ->pluck('students', 'code')
            ->map(fn ($count) => (int) $count)
            ->all();
    }

    /** @return array<string, int> */
    public function segmentCounts(Scope $scope): array
    {
        $counts = $this->activeStudents($scope)
            ->groupBy('r.risk_segment')
            ->selectRaw('r.risk_segment, count(*) AS students')
            ->pluck('students', 'risk_segment');

        return collect(self::SEGMENTS)->mapWithKeys(fn ($segment) => [$segment => (int) ($counts[$segment] ?? 0)])->all();
    }

    public function topRules(Scope $scope, int $limit = 6): array
    {
        $rules = $this->activeStudents($scope)
            ->where('r.risk_segment', 'high')
            ->selectRaw("unnest(string_to_array(r.rules_triggered, ',')) AS rule");

        return DB::connection('dw')->query()->fromSub($rules, 'rules')
            ->selectRaw('rule, count(*) AS students')
            ->groupBy('rule')
            ->orderByDesc('students')
            ->limit($limit)
            ->get()
            ->map(fn ($row) => ['rule' => $row->rule, 'students' => (int) $row->students])
            ->all();
    }
}
