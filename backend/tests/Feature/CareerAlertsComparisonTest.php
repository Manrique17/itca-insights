<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class CareerAlertsComparisonTest extends TestCase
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

    private function activeStudents(?string $career = null, ?string $campus = null): int
    {
        return DB::connection('dw')->table('mining.student_risk_segment as r')
            ->join('dw.dim_career as c', 'c.career_key', '=', 'r.career_key')
            ->join('dw.dim_campus_modality as cm', 'cm.campus_modality_key', '=', 'r.campus_modality_key')
            ->where('r.outcome', 'active')
            ->when($career, fn ($q) => $q->where('c.career_code', $career))
            ->when($campus, fn ($q) => $q->where('cm.campus_code', $campus))
            ->count();
    }

    public function test_career_detail_returns_profile_trend_modules_and_cohorts(): void
    {
        $data = $this->actingAs($this->director())->getJson('/api/careers/IDS')
            ->assertOk()
            ->assertJsonPath('data.career.name', 'Ingeniería en Desarrollo de Software')
            ->assertJsonPath('data.career.duration_cycles', 10)
            ->assertJsonCount(14, 'data.trend')
            ->assertJsonCount(50, 'data.modules')
            ->json('data');

        $modules = collect($data['modules']);
        $this->assertSame([1, 1], [$modules->first()['curriculum_cycle'], $modules->get(1)['curriculum_cycle']]);
        $this->assertTrue($modules->firstWhere('name', 'Algoritmos y Lógica de Programación')['is_bottleneck']);
        $this->assertNotEmpty($data['cohorts']);
        $this->assertSame('IDS', $data['summary']['career'] ?? 'IDS');
    }

    public function test_career_module_failure_uses_full_history_even_for_an_in_progress_period(): void
    {
        $modules = collect($this->actingAs($this->director())->getJson('/api/careers/TDS?period=2026-II')
            ->assertOk()
            ->json('data.modules'));

        $this->assertTrue($modules->every(fn ($module) => $module['failure_rate'] !== null && $module['graded'] > 0));
    }

    public function test_unknown_career_returns_404(): void
    {
        $this->actingAs($this->director())->getJson('/api/careers/XYZ')
            ->assertNotFound()
            ->assertJsonStructure(['message']);
    }

    public function test_coordination_cannot_open_other_careers(): void
    {
        $user = $this->coordinator();

        $this->actingAs($user)->getJson('/api/careers/IDS')->assertForbidden();
        $this->actingAs($user)->getJson('/api/careers/TDS')
            ->assertOk()
            ->assertJsonPath('meta.scope.campus', 'STE');
    }

    public function test_alerts_list_bottlenecks_risk_and_correlation(): void
    {
        $data = $this->actingAs($this->director())->getJson('/api/alerts')->assertOk()->json('data');

        $this->assertCount(12, $data['bottlenecks']);
        $this->assertSame('high', $data['bottlenecks'][0]['severity']);
        $this->assertSame($this->activeStudents(), array_sum($data['risk']['segments']));
        $this->assertGreaterThan(0, $data['correlation']['phi']);
        $this->assertNull($data['correlation']['career']);
    }

    public function test_alerts_are_scoped_for_coordination(): void
    {
        $data = $this->actingAs($this->coordinator())->getJson('/api/alerts')->assertOk()->json('data');

        $this->assertNotEmpty($data['bottlenecks']);
        $this->assertSame(['TDS'], array_values(array_unique(array_column($data['bottlenecks'], 'career'))));
        $this->assertSame($this->activeStudents('TDS', 'STE'), array_sum($data['risk']['segments']));
        $this->assertSame('TDS', $data['correlation']['career']);
    }

    public function test_institutional_comparison_ranks_campuses_and_careers(): void
    {
        $data = $this->actingAs($this->director())->getJson('/api/institutional/comparison')
            ->assertOk()
            ->assertJsonCount(5, 'data.campuses')
            ->assertJsonCount(6, 'data.careers')
            ->json('data');

        $rates = array_column($data['careers'], 'dropout_rate');
        $sorted = $rates;
        rsort($sorted);
        $this->assertSame($sorted, $rates);
        $this->assertArrayHasKey('failure_rate', $data['campuses'][0]);
        $this->assertArrayHasKey('high_risk_active_students', $data['campuses'][0]);
    }

    public function test_institutional_comparison_is_direction_only(): void
    {
        $this->actingAs($this->coordinator())->getJson('/api/institutional/comparison')
            ->assertForbidden()
            ->assertJsonStructure(['message']);
    }
}
