<?php

namespace App\Warehouse;

class PerformanceCube extends Cube
{
    protected const DIMENSIONS = ['career_code', 'module_code', 'period_code', 'campus_code', 'modality', 'shift'];

    protected const VIEW = 'olap.cube_performance';
}
