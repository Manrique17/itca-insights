<?php

namespace App\Http\Controllers;

use App\Http\Requests\FilterRequest;
use App\Http\Responses\WarehouseResponse;
use App\Warehouse\Catalog;
use App\Warehouse\Queries\CareerDetailQuery;
use Illuminate\Http\JsonResponse;

class CareerController extends Controller
{
    public function show(FilterRequest $request, string $code, Catalog $catalog, CareerDetailQuery $query): JsonResponse
    {
        $career = $catalog->careers($code)->first();
        abort_if($career === null, 404, 'Career not found.');

        $user = $request->user();
        abort_if(! $user->isDirection() && $user->career_code !== $code, 403, 'This career is outside your scope.');

        $scope = $request->scope()->withCareer($code);

        return WarehouseResponse::make($query->get($scope, $career), $scope);
    }
}
