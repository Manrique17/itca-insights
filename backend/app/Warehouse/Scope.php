<?php

namespace App\Warehouse;

final readonly class Scope
{
    private const COLUMNS = [
        'career' => 'career_code',
        'period' => 'period_code',
        'campus' => 'campus_code',
        'modality' => 'modality',
        'shift' => 'shift',
    ];

    public function __construct(
        public ?string $period = null,
        public ?string $career = null,
        public ?string $campus = null,
        public ?string $modality = null,
        public ?string $shift = null,
    ) {}

    public function withPeriod(?string $period): self
    {
        return new self($period, $this->career, $this->campus, $this->modality, $this->shift);
    }

    public function withCareer(?string $career): self
    {
        return new self($this->period, $career, $this->campus, $this->modality, $this->shift);
    }

    /** @return array<string, string> cube column => value, only for active filters */
    public function columns(): array
    {
        $columns = [];
        foreach (self::COLUMNS as $property => $column) {
            if ($this->{$property} !== null) {
                $columns[$column] = $this->{$property};
            }
        }

        return $columns;
    }

    public function toArray(): array
    {
        return [
            'period' => $this->period,
            'career' => $this->career,
            'campus' => $this->campus,
            'modality' => $this->modality,
            'shift' => $this->shift,
        ];
    }
}
