<?php

namespace App\Http\Controllers;

use App\Http\Requests\TrendRequest;
use App\Http\Responses\WarehouseResponse;
use App\Warehouse\Queries\EnrollmentTrendQuery;
use Illuminate\Http\JsonResponse;

class EnrollmentTrendController extends Controller
{
    public function __invoke(TrendRequest $request, EnrollmentTrendQuery $query): JsonResponse
    {
        $scope = $request->scope()->withPeriod(null);

        return WarehouseResponse::make($query->get($scope, $request->validated('group_by')), $scope);
    }
}
