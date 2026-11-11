<?php

namespace App\Warehouse;

use Illuminate\Database\Query\Builder;
use Illuminate\Support\Facades\DB;

/**
 * Reads a GROUPING() based OLAP materialized view. Dimensions that are filtered or grouped are
 * kept; all others are read from their rolled-up ("all") rows via the grouping_id bitmask.
 */
abstract class Cube
{
    /** @var list<string> dimension columns in GROUPING() order, most significant bit first */
    protected const DIMENSIONS = [];

    protected const VIEW = '';

    public function slice(Scope $scope, array $groupBy = []): Builder
    {
        $filters = array_intersect_key($scope->columns(), array_flip(static::DIMENSIONS));
        $kept = array_unique([...array_keys($filters), ...$groupBy]);

        $query = DB::connection('dw')->table(static::VIEW)->where('grouping_id', $this->groupingId($kept));
        foreach ($filters as $column => $value) {
            $query->where($column, $value);
        }

        return $query;
    }

    public function groupingId(array $keptDimensions): int
    {
        $count = count(static::DIMENSIONS);
        $id = 0;
        foreach (static::DIMENSIONS as $position => $dimension) {
            if (! in_array($dimension, $keptDimensions, true)) {
                $id |= 1 << ($count - 1 - $position);
            }
        }

        return $id;
    }
}
