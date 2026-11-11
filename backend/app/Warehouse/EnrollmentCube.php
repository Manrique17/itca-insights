<?php

namespace App\Warehouse;

class EnrollmentCube extends Cube
{
    protected const DIMENSIONS = ['career_code', 'period_code', 'campus_code', 'modality', 'shift'];

    protected const VIEW = 'olap.cube_enrollment';
}
