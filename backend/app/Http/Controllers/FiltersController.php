<?php

namespace App\Http\Controllers;

use App\Http\Requests\FilterRequest;
use App\Http\Responses\WarehouseResponse;
use App\Warehouse\Catalog;
use Illuminate\Http\JsonResponse;

class FiltersController extends Controller
{
    public function __invoke(FilterRequest $request, Catalog $catalog): JsonResponse
    {
        $scope = $request->scope();
        $offerings = $catalog->campusModalities($scope->campus);

        return WarehouseResponse::make([
            'current_period' => $catalog->currentPeriod()->code,
            'periods' => $catalog->periods()->map(fn ($period) => [
                'code' => $period->code,
                'year' => $period->year,
                'cycle_number' => $period->cycle_number,
                'is_in_progress' => $period->is_in_progress,
                'dropout_determinable' => $period->dropout_determinable,
            ])->values(),
            'careers' => $catalog->careers($scope->career)->values(),
            'campuses' => $catalog->campuses($scope->campus)->values(),
            'modalities' => $offerings->pluck('modality')->unique()->sort()->values(),
            'shifts' => $offerings->pluck('shift')->unique()->sort()->values(),
        ], $scope);
    }
}
