<?php

namespace App\Warehouse;

use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;

class Catalog
{
    private ?Collection $periods = null;

    public function periods(): Collection
    {
        return $this->periods ??= $this->loadPeriods();
    }

    public function currentPeriod(): object
    {
        return $this->periods()->last();
    }

    public function period(string $code): ?object
    {
        return $this->periods()->firstWhere('code', $code);
    }

    public function previousPeriod(string $code): ?object
    {
        $sequence = $this->period($code)?->sequence;

        return $sequence ? $this->periods()->firstWhere('sequence', $sequence - 1) : null;
    }

    public function careers(?string $only = null): Collection
    {
        return DB::connection('dw')->table('dw.dim_career')
            ->when($only, fn ($q) => $q->where('career_code', $only))
            ->orderBy('career_code')
            ->get(['career_code as code', 'name', 'level', 'duration_cycles'])
            ->map(fn ($row) => [...(array) $row, 'duration_cycles' => (int) $row->duration_cycles]);
    }

    public function campuses(?string $only = null): Collection
    {
        return DB::connection('dw')->table('dw.dim_campus_modality')
            ->when($only, fn ($q) => $q->where('campus_code', $only))
            ->select('campus_code as code', 'campus_name as name', 'city')
            ->distinct()
            ->orderBy('campus_code')
            ->get();
    }

    public function campusModalities(?string $campus = null): Collection
    {
        return DB::connection('dw')->table('dw.dim_campus_modality')
            ->when($campus, fn ($q) => $q->where('campus_code', $campus))
            ->get(['modality', 'shift']);
    }

    public function codes(string $filter): array
    {
        return match ($filter) {
            'period' => $this->periods()->pluck('code')->all(),
            'career' => $this->careers()->pluck('code')->all(),
            'campus' => $this->campuses()->pluck('code')->all(),
            'modality' => $this->campusModalities()->pluck('modality')->unique()->values()->all(),
            'shift' => $this->campusModalities()->pluck('shift')->unique()->values()->all(),
        };
    }

    private function loadPeriods(): Collection
    {
        $rows = DB::connection('dw')->table('dw.dim_time as t')
            ->selectRaw('t.period_code AS code, t.year, t.cycle_number, t.sequence, NOT EXISTS (
                SELECT 1 FROM mart_performance.fact_performance f WHERE f.time_key = t.time_key
            ) AS is_in_progress')
            ->orderBy('t.sequence')
            ->get();

        $lastSequence = (int) $rows->max('sequence');

        // A dropout is only confirmed after two cycles without enrollment, so the last two periods
        // cannot report dropout yet.
        return $rows->map(fn ($row) => (object) [
            'code' => $row->code,
            'year' => (int) $row->year,
            'cycle_number' => (int) $row->cycle_number,
            'sequence' => (int) $row->sequence,
            'is_in_progress' => (bool) $row->is_in_progress,
            'dropout_determinable' => (int) $row->sequence <= $lastSequence - 2,
        ]);
    }
}
