<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class TrendsAndDropoutTest extends TestCase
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

    private function facts(): \Illuminate\Database\Query\Builder
    {
        return DB::connection('dw')->table('mart_enrollment.fact_enrollment as f')
            ->join('dw.dim_time as t', 't.time_key', '=', 'f.time_key')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'f.career_key')
            ->join('dw.dim_campus_modality as cm', 'cm.campus_modality_key', '=', 'f.campus_modality_key');
    }

    public function test_trends_cover_every_period_and_match_facts(): void
    {
        $response = $this->actingAs($this->director())->getJson('/api/enrollment/trends')->assertOk();

        $total = collect($response->json('data.total'));
        $this->assertCount(14, $total);
        $this->assertNull($total->first()['variation_rate']);
        $this->assertSame(
            $this->facts()->where('t.period_code', '2024-II')->count(),
            $total->firstWhere('period', '2024-II')['enrollments'],
        );
        $this->assertNull($response->json('data.breakdown'));
    }

    public function test_trends_breakdown_by_shift_adds_up_to_total(): void
    {
        $data = $this->actingAs($this->director())->getJson('/api/enrollment/trends?group_by=shift')
            ->assertOk()
            ->assertJsonPath('data.breakdown.dimension', 'shift')
            ->json('data');

        $byShift = collect($data['breakdown']['series'])
            ->sum(fn ($series) => collect($series['points'])->firstWhere('period', '2025-I')['enrollments'] ?? 0);
        $this->assertSame(collect($data['total'])->firstWhere('period', '2025-I')['enrollments'], $byShift);
    }

    public function test_trends_breakdown_by_career_has_labels(): void
    {
        $series = $this->actingAs($this->director())->getJson('/api/enrollment/trends?group_by=career')
            ->assertOk()
            ->json('data.breakdown.series');

        $this->assertCount(6, $series);
        $this->assertContains('Ingeniería en Desarrollo de Software', array_column($series, 'label'));
    }

    public function test_trends_are_scoped_for_coordination(): void
    {
        $total = collect($this->actingAs($this->coordinator())->getJson('/api/enrollment/trends?career=IDS')
            ->assertOk()
            ->json('data.total'));

        $expected = $this->facts()->where('t.period_code', '2025-I')
            ->where('c.career_code', 'TDS')->where('cm.campus_code', 'STE')->count();
        $this->assertSame($expected, $total->firstWhere('period', '2025-I')['enrollments']);
    }

    public function test_invalid_group_by_is_rejected(): void
    {
        $this->actingAs($this->director())->getJson('/api/enrollment/trends?group_by=student')
            ->assertStatus(422)
            ->assertJsonValidationErrors(['group_by']);
    }

    public function test_dropout_by_period_hides_undeterminable_periods(): void
    {
        $byPeriod = collect($this->actingAs($this->director())->getJson('/api/dropout')
            ->assertOk()
            ->json('data.by_period'));

        $this->assertCount(14, $byPeriod);
        $this->assertNull($byPeriod->firstWhere('period', '2026-II')['dropout_rate']);
        $this->assertNull($byPeriod->firstWhere('period', '2026-I')['dropouts']);
        $this->assertSame(
            $this->facts()->where('f.is_dropout_point', true)->count(),
            $byPeriod->sum('dropouts'),
        );
    }

    public function test_dropout_by_cohort_covers_every_student(): void
    {
        $byCohort = collect($this->actingAs($this->director())->getJson('/api/dropout')->json('data.by_cohort'));

        $this->assertSame(1500, $byCohort->sum('cohort_size'));
        $this->assertSame('2020-I', $byCohort->first()['cohort']);
    }

    public function test_recent_cohorts_report_dropout_as_not_determinable(): void
    {
        $byCohort = collect($this->actingAs($this->director())->getJson('/api/dropout')->json('data.by_cohort'))
            ->keyBy('cohort');

        $this->assertNull($byCohort['2026-II']['dropout_rate']);
        $this->assertNull($byCohort['2026-I']['dropouts']);
        $this->assertNotNull($byCohort['2025-II']['dropout_rate']);
    }

    public function test_dropout_by_shift_reflects_evening_risk(): void
    {
        $byShift = collect($this->actingAs($this->director())->getJson('/api/dropout')->json('data.by_shift'))
            ->keyBy('shift');

        $this->assertGreaterThan($byShift['morning']['dropout_rate'], $byShift['evening']['dropout_rate']);
    }

    public function test_dropout_by_career_is_scoped(): void
    {
        $this->actingAs($this->director())->getJson('/api/dropout')->assertJsonCount(6, 'data.by_career');

        $this->app['auth']->forgetGuards();

        $this->actingAs($this->coordinator())->getJson('/api/dropout')
            ->assertOk()
            ->assertJsonCount(1, 'data.by_career')
            ->assertJsonPath('data.by_career.0.career', 'TDS');
    }
}
