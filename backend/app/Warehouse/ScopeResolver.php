<?php

namespace App\Warehouse;

use App\Models\User;

class ScopeResolver
{
    /**
     * Coordination users are pinned to their assigned career and campus: request filters can
     * narrow the scope (period, modality, shift) but never widen it.
     */
    public function resolve(User $user, array $filters): Scope
    {
        $career = $filters['career'] ?? null;
        $campus = $filters['campus'] ?? null;

        if (! $user->isDirection()) {
            $career = $user->career_code;
            $campus = $user->campus_code;
        }

        return new Scope(
            period: $filters['period'] ?? null,
            career: $career,
            campus: $campus,
            modality: $filters['modality'] ?? null,
            shift: $filters['shift'] ?? null,
        );
    }
}
