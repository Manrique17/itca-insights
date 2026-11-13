<?php

namespace App\Http\Responses;

use App\Warehouse\Scope;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;

class WarehouseResponse
{
    public static function make(mixed $data, ?Scope $scope = null): JsonResponse
    {
        return response()->json([
            'data' => $data,
            'meta' => [
                'scope' => $scope?->toArray(),
                'data_updated_at' => DB::connection('dw')->table('etl.run_log')
                    ->where('status', 'success')->max('finished_at'),
            ],
        ], options: JSON_UNESCAPED_UNICODE);
    }
}
