<?php

namespace App\Http\Controllers;

use App\Http\Requests\FilterRequest;
use App\Http\Responses\WarehouseResponse;
use App\Warehouse\Queries\AlertsQuery;
use Illuminate\Http\JsonResponse;

class AlertsController extends Controller
{
    public function __invoke(FilterRequest $request, AlertsQuery $query): JsonResponse
    {
        $scope = $request->scope()->withPeriod(null);

        return WarehouseResponse::make($query->get($scope), $scope);
    }
}
