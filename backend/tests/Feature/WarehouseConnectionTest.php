<?php

namespace Tests\Feature;

use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class WarehouseConnectionTest extends TestCase
{
    public function test_root_endpoint_reports_status(): void
    {
        $this->getJson('/')->assertOk()->assertJson(['status' => 'ok']);
    }

    public function test_warehouse_is_reachable(): void
    {
        $periods = DB::connection('dw')->scalar('SELECT count(*) FROM dw.dim_time');

        $this->assertSame(14, (int) $periods);
    }

    public function test_warehouse_connection_is_read_only(): void
    {
        $this->expectException(QueryException::class);

        DB::connection('dw')->insert(
            "INSERT INTO dw.dim_time (period_code, year, cycle_number, sequence, is_historical) VALUES ('2030-I', 2030, 1, 99, false)"
        );
    }

    public function test_portal_tests_run_on_isolated_database(): void
    {
        $this->assertSame('sqlite', DB::connection()->getDriverName());
    }
}
