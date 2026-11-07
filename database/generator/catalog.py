from datetime import date

CAMPUSES = [
    {"code": "STE", "name": "Sede Central Santa Tecla", "city": "Santa Tecla"},
    {"code": "SAN", "name": "Regional Santa Ana", "city": "Santa Ana"},
    {"code": "SMI", "name": "Regional San Miguel", "city": "San Miguel"},
    {"code": "ZAC", "name": "Regional Zacatecoluca", "city": "Zacatecoluca"},
    {"code": "LUN", "name": "MEGATEC La Unión", "city": "La Unión"},
]

CAREERS = [
    {"code": "TDS", "name": "Técnico en Ingeniería de Desarrollo de Software", "level": "technician", "duration_cycles": 4},
    {"code": "IDS", "name": "Ingeniería en Desarrollo de Software", "level": "engineering", "duration_cycles": 10},
    {"code": "THC", "name": "Técnico en Hardware Computacional", "level": "technician", "duration_cycles": 4},
    {"code": "TIE", "name": "Técnico en Ingeniería Eléctrica", "level": "technician", "duration_cycles": 4},
    {"code": "TIC", "name": "Técnico en Ingeniería Civil", "level": "technician", "duration_cycles": 4},
    {"code": "IMT", "name": "Ingeniería Mecatrónica", "level": "engineering", "duration_cycles": 10},
]

# Module names per curriculum cycle; a leading "*" marks a planted bottleneck module.
_CURRICULA = {
    "TDS": [
        ["*Fundamentos de Programación", "*Matemática Aplicada", "Introducción a Sistemas Operativos", "Comunicación Oral y Escrita", "Inglés Técnico I"],
        ["*Programación Orientada a Objetos", "Diseño de Bases de Datos", "Diseño Web con HTML y CSS", "Estadística Aplicada", "Inglés Técnico II"],
        ["Desarrollo de Funciones Avanzadas de Bases de Datos", "Programación Web del Lado del Servidor", "Análisis y Diseño de Sistemas", "Redes de Computadoras", "Ética Profesional"],
        ["Desarrollo de Aplicaciones Móviles", "Tecnologías Web para la Creación de Interfaces Interactivas", "Gestión de Proyectos de Software", "Pruebas y Calidad de Software", "Práctica Profesional"],
    ],
    "IDS": [
        ["*Algoritmos y Lógica de Programación", "*Cálculo Diferencial", "Introducción a la Ingeniería de Software", "Comunicación Oral y Escrita", "Inglés I"],
        ["Programación Estructurada", "Cálculo Integral", "Diseño Web con HTML y CSS", "Fundamentos de Bases de Datos", "Inglés II"],
        ["Programación Orientada a Objetos", "Desarrollo de Funciones Avanzadas de Bases de Datos", "Álgebra Lineal", "Sistemas Operativos", "Inglés III"],
        ["*Estructuras de Datos", "Programación Web del Lado del Servidor", "Estadística y Probabilidad", "Redes de Computadoras", "Inglés IV"],
        ["Tecnologías Web para la Creación de Interfaces Interactivas", "Análisis y Diseño de Sistemas", "Ingeniería de Requerimientos", "Física Aplicada", "Ética Profesional"],
        ["Desarrollo de Aplicaciones Móviles", "Arquitectura de Software", "Administración de Bases de Datos", "Métodos Numéricos", "Emprendimiento"],
        ["Desarrollo de Servicios Web y APIs", "Inteligencia de Negocios", "Seguridad Informática", "Investigación de Operaciones", "Gestión de Proyectos de Software"],
        ["Computación en la Nube", "Pruebas y Calidad de Software", "Patrones de Diseño", "Interacción Humano-Computador", "Metodología de la Investigación"],
        ["DevOps e Integración Continua", "Inteligencia Artificial Aplicada", "Auditoría de Sistemas", "Formulación y Evaluación de Proyectos", "Seminario de Innovación Tecnológica"],
        ["Práctica Profesional", "Trabajo de Graduación", "Legislación Informática", "Liderazgo y Ética Empresarial", "Optativa Tecnológica"],
    ],
    "THC": [
        ["*Fundamentos de Electricidad", "*Matemática Aplicada", "Ensamble y Configuración de Computadoras", "Comunicación Oral y Escrita", "Inglés Técnico I"],
        ["*Electrónica Digital", "Sistemas Operativos", "Mantenimiento Preventivo de Equipo Informático", "Física Aplicada", "Inglés Técnico II"],
        ["Diagnóstico y Reparación de Hardware", "Redes de Área Local", "Microcontroladores", "Soporte Técnico a Usuarios", "Ética Profesional"],
        ["Administración de Servidores", "Reparación de Dispositivos Móviles", "Cableado Estructurado", "Gestión de Servicios de TI", "Práctica Profesional"],
    ],
    "TIE": [
        ["*Circuitos Eléctricos I", "*Matemática Aplicada", "Dibujo Técnico", "Comunicación Oral y Escrita", "Seguridad Industrial"],
        ["*Circuitos Eléctricos II", "Instalaciones Eléctricas Residenciales", "Mediciones Eléctricas", "Física Aplicada", "Inglés Técnico"],
        ["Máquinas Eléctricas", "Instalaciones Eléctricas Industriales", "Electrónica Industrial", "Controles Eléctricos", "Ética Profesional"],
        ["Sistemas de Distribución Eléctrica", "Controladores Lógicos Programables", "Energías Renovables", "Gestión del Mantenimiento Eléctrico", "Práctica Profesional"],
    ],
    "TIC": [
        ["*Dibujo Técnico", "*Matemática Aplicada", "Materiales de Construcción", "Comunicación Oral y Escrita", "Seguridad Ocupacional"],
        ["Topografía I", "*Mecánica de Suelos", "Dibujo Asistido por Computadora", "Física Aplicada", "Inglés Técnico"],
        ["Topografía II", "Resistencia de Materiales", "Tecnología del Concreto", "Instalaciones Hidráulicas y Sanitarias", "Ética Profesional"],
        ["Presupuestos de Obra", "Supervisión de Obras", "Diseño Estructural Básico", "Administración de la Construcción", "Práctica Profesional"],
    ],
    "IMT": [
        ["*Cálculo Diferencial", "Fundamentos de Programación", "Dibujo Técnico", "Comunicación Oral y Escrita", "Inglés I"],
        ["*Cálculo Integral", "Circuitos Eléctricos", "Física Mecánica", "Química General", "Inglés II"],
        ["Ecuaciones Diferenciales", "Electrónica Analógica", "Electromagnetismo", "Dibujo Asistido por Computadora", "Inglés III"],
        ["Electrónica Digital", "Mecánica de Materiales", "Programación de Microcontroladores", "Estadística Aplicada", "Inglés IV"],
        ["*Sistemas de Control", "Neumática e Hidráulica", "Máquinas Eléctricas", "Procesos de Manufactura", "Ética Profesional"],
        ["Controladores Lógicos Programables", "Electrónica de Potencia", "Diseño Mecánico", "Instrumentación Industrial", "Emprendimiento"],
        ["Robótica Industrial", "Sistemas Embebidos", "Manufactura Asistida por Computadora", "Redes Industriales", "Gestión de Proyectos"],
        ["Visión Artificial", "Automatización Industrial", "Mantenimiento Industrial", "Internet de las Cosas", "Metodología de la Investigación"],
        ["Sistemas SCADA", "Industria 4.0", "Diseño de Sistemas Mecatrónicos", "Formulación y Evaluación de Proyectos", "Seminario de Innovación"],
        ["Práctica Profesional", "Trabajo de Graduación", "Gestión de la Calidad", "Liderazgo y Ética Empresarial", "Optativa Tecnológica"],
    ],
}


def _build_modules():
    modules = []
    for career_code, cycles in _CURRICULA.items():
        for cycle_number, names in enumerate(cycles, start=1):
            for position, raw_name in enumerate(names, start=1):
                is_bottleneck = raw_name.startswith("*")
                name = raw_name.lstrip("*")
                modules.append({
                    "code": f"{career_code}{cycle_number:02d}{position}",
                    "name": name,
                    "credits": 6 if name in ("Práctica Profesional", "Trabajo de Graduación") else 4,
                    "career_code": career_code,
                    "curriculum_cycle": cycle_number,
                    "is_bottleneck": is_bottleneck,
                })
    return modules


MODULES = _build_modules()

# Limited offering mix (career, campus, modality, shift, relative weight) based on the
# public per-campus catalog of itca.edu.sv; weights drive how many students each gets.
OFFERINGS = [
    {"career_code": "TDS", "campus_code": "STE", "modality": "in_person", "shift": "morning", "weight": 1.6},
    {"career_code": "TDS", "campus_code": "STE", "modality": "in_person", "shift": "evening", "weight": 1.1},
    {"career_code": "TDS", "campus_code": "STE", "modality": "virtual", "shift": "weekend", "weight": 1.0},
    {"career_code": "IDS", "campus_code": "STE", "modality": "in_person", "shift": "morning", "weight": 1.6},
    {"career_code": "IDS", "campus_code": "STE", "modality": "blended", "shift": "evening", "weight": 1.0},
    {"career_code": "THC", "campus_code": "STE", "modality": "in_person", "shift": "morning", "weight": 1.0},
    {"career_code": "TIE", "campus_code": "STE", "modality": "in_person", "shift": "morning", "weight": 1.0},
    {"career_code": "TIE", "campus_code": "STE", "modality": "in_person", "shift": "evening", "weight": 0.8},
    {"career_code": "TIC", "campus_code": "STE", "modality": "in_person", "shift": "morning", "weight": 1.0},
    {"career_code": "IMT", "campus_code": "STE", "modality": "in_person", "shift": "morning", "weight": 1.2},
    {"career_code": "TDS", "campus_code": "SAN", "modality": "in_person", "shift": "morning", "weight": 1.0},
    {"career_code": "THC", "campus_code": "SAN", "modality": "in_person", "shift": "morning", "weight": 0.8},
    {"career_code": "TIE", "campus_code": "SAN", "modality": "in_person", "shift": "evening", "weight": 0.8},
    {"career_code": "TDS", "campus_code": "SMI", "modality": "in_person", "shift": "morning", "weight": 1.0},
    {"career_code": "TIC", "campus_code": "SMI", "modality": "in_person", "shift": "morning", "weight": 0.8},
    {"career_code": "TIE", "campus_code": "SMI", "modality": "in_person", "shift": "evening", "weight": 0.8},
    {"career_code": "TDS", "campus_code": "ZAC", "modality": "in_person", "shift": "morning", "weight": 0.9},
    {"career_code": "THC", "campus_code": "ZAC", "modality": "in_person", "shift": "afternoon", "weight": 0.8},
    {"career_code": "TDS", "campus_code": "LUN", "modality": "in_person", "shift": "morning", "weight": 0.9},
]


def _build_periods():
    periods = []
    sequence = 1
    for year in range(2020, 2027):
        for cycle_number in (1, 2):
            start = date(year, 1, 16) if cycle_number == 1 else date(year, 7, 15)
            end = date(year, 6, 30) if cycle_number == 1 else date(year, 12, 15)
            periods.append({
                "code": f"{year}-{'I' if cycle_number == 1 else 'II'}",
                "year": year,
                "cycle_number": cycle_number,
                "sequence": sequence,
                "start_date": start,
                "end_date": end,
            })
            sequence += 1
    return periods


PERIODS = _build_periods()
OLTP_FIRST_YEAR = 2023
CURRENT_PERIOD = "2026-II"

REGIONS = {
    "STE": {"La Libertad": ["Santa Tecla", "Colón", "Antiguo Cuscatlán", "Zaragoza"],
            "San Salvador": ["San Salvador", "Soyapango", "Mejicanos", "Apopa"]},
    "SAN": {"Santa Ana": ["Santa Ana", "Chalchuapa", "Metapán"],
            "Ahuachapán": ["Ahuachapán", "Atiquizaya"]},
    "SMI": {"San Miguel": ["San Miguel", "Chinameca", "Ciudad Barrios"],
            "Usulután": ["Usulután", "Santiago de María"],
            "Morazán": ["San Francisco Gotera"]},
    "ZAC": {"La Paz": ["Zacatecoluca", "Olocuilta", "San Pedro Masahuat"],
            "San Vicente": ["San Vicente", "Tecoluca"]},
    "LUN": {"La Unión": ["La Unión", "Conchagua", "Santa Rosa de Lima"]},
}

FIRST_NAMES = {
    "F": ["María", "Ana", "Sofía", "Daniela", "Gabriela", "Fátima", "Andrea", "Valeria", "Karla", "Alejandra",
          "Paola", "Jennifer", "Katherine", "Michelle", "Raquel", "Carolina", "Diana", "Rocío", "Gloria", "Elena"],
    "M": ["José", "Carlos", "Luis", "Juan", "Kevin", "Mario", "Óscar", "Josué", "Daniel", "Alejandro",
          "Fernando", "Ricardo", "Diego", "Javier", "Edwin", "Bryan", "Rodrigo", "Miguel", "Francisco", "Erick"],
}
LAST_NAMES = ["Hernández", "López", "Martínez", "García", "Rodríguez", "Pérez", "Ramírez", "Flores", "Rivera", "Cruz",
              "Gómez", "Mejía", "Romero", "Alvarado", "Portillo", "Henríquez", "Ayala", "Guevara", "Chávez", "Menjívar",
              "Orellana", "Aguilar", "Sánchez", "Molina", "Castillo", "Argueta", "Quintanilla", "Majano", "Bonilla", "Escobar"]

WITHDRAWAL_REASONS = ["Motivos económicos", "Motivos laborales", "Problemas de salud", "Cambio de residencia", "Motivos familiares"]
