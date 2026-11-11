<?php

namespace App\Http\Controllers;

use App\Http\Requests\FilterRequest;
use App\Http\Responses\WarehouseResponse;
use App\Warehouse\Queries\DropoutQuery;
use Illuminate\Http\JsonResponse;

class DropoutController extends Controller
{
    public function __invoke(FilterRequest $request, DropoutQuery $query): JsonResponse
    {
        $scope = $request->scope()->withPeriod(null);

        return WarehouseResponse::make($query->get($scope), $scope);
    }
}
