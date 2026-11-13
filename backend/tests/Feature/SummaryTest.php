<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class SummaryTest extends TestCase
{
    use RefreshDatabase;

    private function director(): User
    {
        return User::factory()->direction()->create();
    }

    private function coordinator(): User
    {
        return User::factory()->coordination('TDS', 'STE')->create();
    }

    private function factEnrollments(string $period, ?string $career = null, ?string $campus = null): int
    {
        return (int) DB::connection('dw')->table('mart_enrollment.fact_enrollment as f')
            ->join('dw.dim_time as t', 't.time_key', '=', 'f.time_key')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'f.career_key')
            ->join('dw.dim_campus_modality as cm', 'cm.campus_modality_key', '=', 'f.campus_modality_key')
            ->where('t.period_code', $period)
            ->when($career, fn ($q) => $q->where('c.career_code', $career))
            ->when($campus, fn ($q) => $q->where('cm.campus_code', $campus))
            ->count();
    }

    public function test_filters_for_direction_include_whole_institution(): void
    {
        $this->actingAs($this->director())->getJson('/api/filters')
            ->assertOk()
            ->assertJsonCount(14, 'data.periods')
            ->assertJsonCount(6, 'data.careers')
            ->assertJsonCount(5, 'data.campuses')
            ->assertJsonPath('data.current_period', '2026-II')
            ->assertJsonPath('data.periods.13', [
                'code' => '2026-II', 'year' => 2026, 'cycle_number' => 2, 'is_in_progress' => true,
                'dropout_determinable' => false,
            ]);
    }

    public function test_filters_for_coordination_are_limited_to_assignment(): void
    {
        $this->actingAs($this->coordinator())->getJson('/api/filters')
            ->assertOk()
            ->assertJsonCount(14, 'data.periods')
            ->assertJsonPath('data.careers.0.code', 'TDS')
            ->assertJsonCount(1, 'data.careers')
            ->assertJsonPath('data.campuses.0.code', 'STE')
            ->assertJsonCount(1, 'data.campuses');
    }

    public function test_summary_matches_fact_table(): void
    {
        $response = $this->actingAs($this->director())->getJson('/api/summary?period=2024-I')->assertOk();

        $response->assertJsonPath('data.period.code', '2024-I')
            ->assertJsonPath('data.enrollments', $this->factEnrollments('2024-I'))
            ->assertJsonPath('data.previous_enrollments', $this->factEnrollments('2023-II'))
            ->assertJsonPath('meta.scope.period', '2024-I');

        $this->assertIsFloat($response->json('data.failure_rate'));
        $this->assertIsFloat($response->json('data.enrollment_variation_rate'));
    }

    public function test_summary_defaults_to_current_period(): void
    {
        $this->actingAs($this->director())->getJson('/api/summary')
            ->assertOk()
            ->assertJsonPath('data.period.code', '2026-II')
            ->assertJsonPath('data.period.is_in_progress', true)
            ->assertJsonPath('data.period.dropout_determinable', false)
            ->assertJsonPath('data.failure_rate', null)
            ->assertJsonPath('data.dropout_rate', null);
    }

    public function test_coordination_scope_cannot_be_widened(): void
    {
        $this->actingAs($this->coordinator())->getJson('/api/summary?period=2024-I&career=IDS&campus=SMI')
            ->assertOk()
            ->assertJsonPath('data.enrollments', $this->factEnrollments('2024-I', 'TDS', 'STE'))
            ->assertJsonPath('meta.scope.career', 'TDS')
            ->assertJsonPath('meta.scope.campus', 'STE');
    }

    public function test_direction_can_slice_by_three_dimensions(): void
    {
        $this->actingAs($this->director())->getJson('/api/summary?period=2024-I&career=TIE&campus=SMI')
            ->assertOk()
            ->assertJsonPath('data.enrollments', $this->factEnrollments('2024-I', 'TIE', 'SMI'));
    }

    public function test_unknown_filter_values_are_rejected(): void
    {
        $this->actingAs($this->director())->getJson('/api/summary?period=2030-I&career=XYZ&shift=night')
            ->assertStatus(422)
            ->assertJsonValidationErrors(['period', 'career', 'shift']);
    }

    public function test_summary_requires_authentication(): void
    {
        $this->getJson('/api/summary')->assertUnauthorized();
    }

    public function test_risk_and_bottleneck_counts_respect_scope(): void
    {
        $all = $this->actingAs($this->director())->getJson('/api/summary')->json('data');
        $this->app['auth']->forgetGuards();
        $scoped = $this->actingAs($this->coordinator())->getJson('/api/summary')->json('data');

        $this->assertGreaterThan(0, $scoped['high_risk_active_students']);
        $this->assertLessThan($all['high_risk_active_students'], $scoped['high_risk_active_students']);
        $this->assertLessThan($all['bottleneck_modules'], $scoped['bottleneck_modules']);
    }

    public function test_cors_preflight_allows_frontend_origin(): void
    {
        $this->call('OPTIONS', '/api/summary', [], [], [], [
            'HTTP_ORIGIN' => 'http://localhost:5173',
            'HTTP_ACCESS_CONTROL_REQUEST_METHOD' => 'GET',
        ])->assertHeader('Access-Control-Allow-Origin', 'http://localhost:5173');
    }
}
