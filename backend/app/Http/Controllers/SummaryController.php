<?php

namespace App\Http\Controllers;

use App\Http\Requests\FilterRequest;
use App\Http\Responses\WarehouseResponse;
use App\Warehouse\Catalog;
use App\Warehouse\Queries\SummaryQuery;
use Illuminate\Http\JsonResponse;

class SummaryController extends Controller
{
    public function __invoke(FilterRequest $request, Catalog $catalog, SummaryQuery $query): JsonResponse
    {
        $scope = $request->scope();
        $scope = $scope->withPeriod($scope->period ?? $catalog->currentPeriod()->code);

        return WarehouseResponse::make($query->get($scope), $scope);
    }
}
