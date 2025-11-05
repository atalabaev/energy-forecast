"""
EnergyForecast - Система прогнозирования энергопотребления

Модуль включает:
- database.py - работа с базой данных
- ml_model.py - ML модель для прогнозирования  
- data_generator.py - генератор тестовых данных
- utils.py - вспомогательные функции
"""

__version__ = '1.0.0'
__author__ = 'EnergyForecast Team'
__description__ = 'Система прогнозирования потребления электроэнергии'

# Импорты для удобства
from .database import DatabaseManager
from .ml_model import EnergyModel
from .data_generator import DataGenerator
from .utils import (
    format_timestamp,
    calculate_statistics,
    prepare_chart_data,
    validate_energy_data
)

__all__ = [
    'DatabaseManager',
    'EnergyModel', 
    'DataGenerator',
    'format_timestamp',
    'calculate_statistics',
    'prepare_chart_data',
    'validate_energy_data'
]