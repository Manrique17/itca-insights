<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->string('role', 20)->default('coordination')->after('email');
            $table->string('career_code', 10)->nullable()->after('role');
            $table->string('campus_code', 10)->nullable()->after('career_code');
        });
    }

    public function down(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->dropColumn(['role', 'career_code', 'campus_code']);
        });
    }
};
