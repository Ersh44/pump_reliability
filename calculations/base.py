from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class PumpType(Enum):
    CENTRIFUGAL = "Центробежный"
    GEAR = "Шестерёнчатый"
    PISTON = "Поршневой"
    VORTEX = "Вихревой"
    SCREW = "Винтовой"
    OTHER = "Другой"


class ConnectionType(Enum):
    SERIES = "Последовательная"
    PARALLEL = "Параллельная"
    MIXED = "Смешанная"


class WorkMode(Enum):
    CONTINUOUS = "Непрерывный"
    CYCLICAL = "Циклический"
    PERIODIC = "Периодический"


class ReliabilityDistribution(Enum):
    EXPONENTIAL = "Экспоненциальное"
    WEIBULL = "Вейбулла"
    NORMAL = "Нормальное"
    LOGNORMAL = "Логнормальное"


@dataclass
class PumpSpec:
    pump_type: PumpType = PumpType.CENTRIFUGAL
    brand: str = ""
    manufacturer: str = ""
    nominal_flow: float = 0.0       # м³/ч
    nominal_head: float = 0.0       # м
    nominal_pressure: float = 0.0   # МПа
    nominal_power: float = 0.0      # кВт
    nominal_rpm: float = 0.0        # об/мин
    efficiency: float = 0.0         # КПД, доля
    mass: float = 0.0               # кг


@dataclass
class UnitData:
    name: str
    reliability: float = 0.99       # вероятность безотказной работы за T_0
    mtbf: float = 0.0               # средняя наработка до отказа, ч
    mttr: float = 0.0               # среднее время восстановления, ч
    failure_rate: float = 0.0       # интенсивность отказов, 1/ч
    has_reserve: bool = False
    reserve_count: int = 0          # количество резервных элементов


@dataclass
class WorkConditions:
    medium: str = ""                # тип среды
    temperature: float = 20.0       # °C
    pressure_in: float = 0.0        # МПа
    pressure_out: float = 0.0       # МПа
    viscosity: float = 1.0          # мПа·с
    density: float = 1000.0         # кг/м³
    solid_content: float = 0.0      # %
    work_hours_per_day: float = 24.0
    start_per_day: int = 1
    work_mode: WorkMode = WorkMode.CONTINUOUS


@dataclass
class ReliabilityRequirements:
    required_probability: float = 0.95   # требуемая P(t) на интервал T
    required_readiness: float = 0.95     # требуемый K_г
    analysis_interval: float = 8760.0    # интервал анализа, ч (1 год)
    max_downtime_cost: float = 0.0       # максимальные потери от простоя, руб/ч


@dataclass
class FailureStatistics:
    failure_times: list = field(default_factory=list)  # массив наработок до отказа, ч
    censored_times: list = field(default_factory=list)  # наработки ещё не отказавших (цензурированные), ч
    distribution: ReliabilityDistribution = ReliabilityDistribution.EXPONENTIAL
    total_units: int = 1              # количество насосов в парке
    total_operating_hours: float = 0.0  # суммарная наработка парка, ч
    total_failures: int = 0           # общее количество отказов


@dataclass
class RepairData:
    mttr: float = 4.0                 # среднее время восстановления, ч
    spare_parts_available: bool = True
    personnel_qualification: str = "Средняя"
    diagnostics_available: bool = False


@dataclass
class PumpData:
    spec: PumpSpec = field(default_factory=PumpSpec)
    conditions: WorkConditions = field(default_factory=WorkConditions)
    requirements: ReliabilityRequirements = field(default_factory=ReliabilityRequirements)
    units: list = field(default_factory=list)  # список UnitData
    failure_stats: FailureStatistics = field(default_factory=FailureStatistics)
    repair: RepairData = field(default_factory=RepairData)
    connection_type: ConnectionType = ConnectionType.SERIES
