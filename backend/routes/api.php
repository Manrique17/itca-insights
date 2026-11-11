<?php

use App\Http\Controllers\AuthController;
use App\Http\Controllers\DropoutController;
use App\Http\Controllers\EnrollmentTrendController;
use App\Http\Controllers\FiltersController;
use App\Http\Controllers\SummaryController;
use Illuminate\Support\Facades\Route;

Route::post('/auth/login', [AuthController::class, 'login'])->middleware('throttle:10,1');

Route::middleware('auth:sanctum')->group(function () {
    Route::get('/auth/me', [AuthController::class, 'me']);
    Route::post('/auth/logout', [AuthController::class, 'logout']);

    Route::get('/filters', FiltersController::class);
    Route::get('/summary', SummaryController::class);
    Route::get('/enrollment/trends', EnrollmentTrendController::class);
    Route::get('/dropout', DropoutController::class);
});
