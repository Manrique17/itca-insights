<?php

namespace App\Http\Requests;

use Illuminate\Validation\Rule;

class TrendRequest extends FilterRequest
{
    public const GROUPINGS = ['career', 'campus', 'modality', 'shift'];

    public function rules(): array
    {
        return [...parent::rules(), 'group_by' => ['nullable', Rule::in(self::GROUPINGS)]];
    }
}
