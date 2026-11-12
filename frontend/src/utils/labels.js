export const MODALITY_LABELS = {
  in_person: 'Presencial',
  virtual: 'Virtual',
  blended: 'Semipresencial',
}

export const SHIFT_LABELS = {
  morning: 'Matutina',
  afternoon: 'Vespertina',
  evening: 'Nocturna',
  weekend: 'Fin de semana',
}

export const SEVERITY_LABELS = {
  high: 'Severidad alta',
  medium: 'Severidad media',
  info: 'Informativa',
}

export const RISK_LABELS = {
  high: 'Riesgo alto',
  medium: 'Riesgo medio',
  low: 'Riesgo bajo',
}

export const RULE_LABELS = {
  R1_EARLY_FAILURE: '2 o más materias reprobadas en el primer ciclo',
  R2_ACCUMULATED_FAILURE: '4 o más reprobadas con promedio menor a 6.5',
  R3_WITHDRAWAL_WITH_FAILURES: 'Retiro previo y 2 o más reprobadas al inicio',
  R4_SINGLE_EARLY_FAILURE: 'Una materia reprobada en el primer ciclo',
  R5_LOW_AVERAGE: 'Promedio menor a 7.0',
  R6_RISKY_SHIFT_WITH_FAILURES: 'Jornada nocturna o fin de semana con 2 o más reprobadas',
}

export const labelFor = (labels, code) => labels[code] ?? code
