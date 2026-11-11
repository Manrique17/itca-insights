<?php

namespace App\Http\Requests;

use App\Warehouse\Catalog;
use App\Warehouse\Scope;
use App\Warehouse\ScopeResolver;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class FilterRequest extends FormRequest
{
    public const FILTERS = ['period', 'career', 'campus', 'modality', 'shift'];

    public function rules(): array
    {
        $catalog = $this->container->make(Catalog::class);

        return collect(self::FILTERS)
            ->mapWithKeys(fn (string $filter) => [$filter => ['nullable', 'string', Rule::in($catalog->codes($filter))]])
            ->all();
    }

    public function scope(): Scope
    {
        return $this->container->make(ScopeResolver::class)->resolve($this->user(), $this->validated());
    }
}
