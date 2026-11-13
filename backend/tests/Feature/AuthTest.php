<?php

namespace Tests\Feature;

use App\Models\User;
use Database\Seeders\DemoUserSeeder;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Route;
use Tests\TestCase;

class AuthTest extends TestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();

        Route::middleware(['api', 'auth:sanctum', 'role:direction'])
            ->get('/api/_test/direction-only', fn () => response()->json(['data' => 'ok']));
    }

    public function test_login_returns_token_and_user_scope(): void
    {
        User::factory()->coordination('TDS', 'STE')->create(['email' => 'coord@itca.edu.sv']);

        $response = $this->postJson('/api/auth/login', ['email' => 'coord@itca.edu.sv', 'password' => 'password']);

        $response->assertOk()
            ->assertJsonStructure(['data' => ['token', 'user' => ['id', 'name', 'email', 'role', 'scope']]])
            ->assertJsonPath('data.user.role', 'coordination')
            ->assertJsonPath('data.user.scope', ['career_code' => 'TDS', 'campus_code' => 'STE']);
    }

    public function test_login_with_wrong_password_returns_422(): void
    {
        User::factory()->direction()->create(['email' => 'dir@itca.edu.sv']);

        $this->postJson('/api/auth/login', ['email' => 'dir@itca.edu.sv', 'password' => 'wrong'])
            ->assertStatus(422)
            ->assertJsonStructure(['message', 'errors' => ['email']]);
    }

    public function test_login_requires_email_and_password(): void
    {
        $this->postJson('/api/auth/login', [])
            ->assertStatus(422)
            ->assertJsonValidationErrors(['email', 'password']);
    }

    public function test_unauthenticated_request_returns_json_401(): void
    {
        $this->get('/api/auth/me')
            ->assertStatus(401)
            ->assertHeader('Content-Type', 'application/json')
            ->assertJson(['message' => 'Unauthenticated.']);
    }

    public function test_me_returns_the_authenticated_user(): void
    {
        $user = User::factory()->direction()->create();
        $token = $user->createToken('portal')->plainTextToken;

        $this->withToken($token)->getJson('/api/auth/me')
            ->assertOk()
            ->assertJsonPath('data.email', $user->email)
            ->assertJsonPath('data.role', 'direction')
            ->assertJsonPath('data.scope', null);
    }

    public function test_logout_revokes_the_current_token(): void
    {
        $user = User::factory()->direction()->create();
        $token = $user->createToken('portal')->plainTextToken;

        $this->withToken($token)->postJson('/api/auth/logout')->assertNoContent();

        $this->assertDatabaseCount('personal_access_tokens', 0);
    }

    public function test_role_middleware_blocks_other_roles(): void
    {
        $coordinator = User::factory()->coordination('TDS', 'STE')->create();
        $director = User::factory()->direction()->create();

        $this->withToken($coordinator->createToken('portal')->plainTextToken)
            ->getJson('/api/_test/direction-only')
            ->assertForbidden()
            ->assertJsonStructure(['message']);

        $this->app['auth']->forgetGuards();

        $this->withToken($director->createToken('portal')->plainTextToken)
            ->getJson('/api/_test/direction-only')
            ->assertOk();
    }

    public function test_demo_user_seeder_is_idempotent(): void
    {
        $this->seed(DemoUserSeeder::class);
        $this->seed(DemoUserSeeder::class);

        $this->assertDatabaseCount('users', 3);
        $this->assertDatabaseHas('users', ['email' => 'direccion@itca.edu.sv', 'role' => 'direction']);
        $this->assertDatabaseHas('users', [
            'email' => 'coordinacion.tds.ste@itca.edu.sv', 'career_code' => 'TDS', 'campus_code' => 'STE',
        ]);
    }

    public function test_unknown_api_route_returns_json_404(): void
    {
        $this->get('/api/does-not-exist')
            ->assertNotFound()
            ->assertHeader('Content-Type', 'application/json');
    }
}
