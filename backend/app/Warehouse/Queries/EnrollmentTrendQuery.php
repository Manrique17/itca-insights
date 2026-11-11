<?php

namespace App\Warehouse\Queries;

use App\Warehouse\Catalog;
use App\Warehouse\EnrollmentCube;
use App\Warehouse\Scope;
use Illuminate\Support\Collection;

class EnrollmentTrendQuery
{
    private const COLUMNS = [
        'career' => 'career_code',
        'campus' => 'campus_code',
        'modality' => 'modality',
        'shift' => 'shift',
    ];

    public function __construct(
        private readonly Catalog $catalog,
        private readonly EnrollmentCube $cube,
    ) {}

    public function get(Scope $scope, ?string $groupBy): array
    {
        $scope = $scope->withPeriod(null);

        return [
            'total' => $this->withVariation($this->series($scope)),
            'breakdown' => $groupBy ? [
                'dimension' => $groupBy,
                'series' => $this->breakdown($scope, $groupBy),
            ] : null,
        ];
    }

    private function series(Scope $scope): Collection
    {
        $rows = $this->cube->slice($scope, ['period_code'])->get()->keyBy('period_code');

        return $this->catalog->periods()->map(fn ($period) => [
            'period' => $period->code,
            'enrollments' => (int) ($rows[$period->code]->enrollments ?? 0),
            'students' => (int) ($rows[$period->code]->students ?? 0),
            'withdrawals' => (int) ($rows[$period->code]->withdrawals ?? 0),
            'reinstatements' => (int) ($rows[$period->code]->reinstatements ?? 0),
        ])->values();
    }

    private function withVariation(Collection $points): Collection
    {
        $previous = null;

        return $points->map(function (array $point) use (&$previous) {
            $point['variation_rate'] = $previous
                ? round(($point['enrollments'] - $previous) / $previous, 4) : null;
            $previous = $point['enrollments'];

            return $point;
        });
    }

    private function breakdown(Scope $scope, string $groupBy): Collection
    {
        $column = self::COLUMNS[$groupBy];
        $labels = $this->labels($groupBy);
        $periods = $this->catalog->periods()->pluck('code');

        return $this->cube->slice($scope, ['period_code', $column])->get()
            ->groupBy($column)
            ->map(function (Collection $rows, string $code) use ($labels, $periods) {
                $byPeriod = $rows->keyBy('period_code');

                return [
                    'code' => $code,
                    'label' => $labels[$code] ?? $code,
                    'points' => $periods->map(fn ($period) => [
                        'period' => $period,
                        'enrollments' => (int) ($byPeriod[$period]->enrollments ?? 0),
                    ])->values(),
                ];
            })
            ->sortBy('code')
            ->values();
    }

    private function labels(string $groupBy): array
    {
        return match ($groupBy) {
            'career' => $this->catalog->careers()->pluck('name', 'code')->all(),
            'campus' => $this->catalog->campuses()->pluck('name', 'code')->all(),
            default => [],
        };
    }
}
