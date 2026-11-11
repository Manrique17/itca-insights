<?php

namespace Database\Seeders;

use App\Enums\Role;
use App\Models\User;
use Illuminate\Database\Seeder;

class DemoUserSeeder extends Seeder
{
    public const PASSWORD = 'Itca2026!';

    private const USERS = [
        ['email' => 'direccion@itca.edu.sv', 'name' => 'Dirección Académica', 'role' => Role::Direction,
            'career_code' => null, 'campus_code' => null],
        ['email' => 'coordinacion.tds.ste@itca.edu.sv', 'name' => 'Coordinación TDS Santa Tecla',
            'role' => Role::Coordination, 'career_code' => 'TDS', 'campus_code' => 'STE'],
        ['email' => 'coordinacion.tie.smi@itca.edu.sv', 'name' => 'Coordinación TIE San Miguel',
            'role' => Role::Coordination, 'career_code' => 'TIE', 'campus_code' => 'SMI'],
    ];

    public function run(): void
    {
        foreach (self::USERS as $user) {
            User::updateOrCreate(['email' => $user['email']], [...$user, 'password' => self::PASSWORD]);
        }
    }
}
