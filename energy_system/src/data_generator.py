import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

class DataGenerator:
    def __init__(self):
        self.seasonal_patterns = {
            'winter': {'base': 1.8, 'amplitude': 0.6},
            'spring': {'base': 1.4, 'amplitude': 0.4},
            'summer': {'base': 1.6, 'amplitude': 0.7},
            'autumn': {'base': 1.5, 'amplitude': 0.5}
        }
    
    def get_season(self, month):
        """Определение сезона по месяцу"""
        if month in [12, 1, 2]:
            return 'winter'
        elif month in [3, 4, 5]:
            return 'spring'
        elif month in [6, 7, 8]:
            return 'summer'
        else:
            return 'autumn'
    
    def generate_energy_data(self, days=90, start_date=None):
        """Генерация реалистичных данных энергопотребления"""
        if start_date is None:
            start_date = datetime.now() - timedelta(days=days)
        
        # Генерируем временные метки
        dates = pd.date_range(start_date, periods=days*24, freq='H')
        
        data = []
        
        for date in dates:
            season = self.get_season(date.month)
            season_params = self.seasonal_patterns[season]
            
            # Базовое потребление + сезонность
            base = season_params['base']
            amplitude = season_params['amplitude']
            
            # Суточные паттерны
            hour = date.hour
            if 0 <= hour <= 6:      # Ночь
                pattern = 0.3 + 0.2 * np.sin(2 * np.pi * hour / 24)
            elif 7 <= hour <= 9:    # Утренний пик
                pattern = 0.8 + 0.4 * np.sin(2 * np.pi * hour / 24)
            elif 10 <= hour <= 16:  # День
                pattern = 0.5 + 0.3 * np.sin(2 * np.pi * hour / 24)
            elif 17 <= hour <= 21:  # Вечерний пик
                pattern = 1.0 + 0.5 * np.sin(2 * np.pi * hour / 24)
            else:                   # Позний вечер
                pattern = 0.6 + 0.3 * np.sin(2 * np.pi * hour / 24)
            
            # Выходные дни - другой паттерн
            is_weekend = date.weekday() >= 5
            if is_weekend:
                pattern *= 0.8  # Меньше потребления в выходные
            
            # Случайные колебания
            noise = np.random.normal(0, 0.1)
            
            # Финальное потребление
            active_power = base + amplitude * pattern + noise
            active_power = max(active_power, 0.1)  # Не может быть отрицательным
            
            # Сопутствующие данные
            reactive_power = active_power * 0.1 + np.random.normal(0, 0.02)
            voltage = 220 + np.random.normal(0, 5)  # Напряжение
            temperature = 20 + 10 * np.sin(2 * np.pi * date.hour / 24) + np.random.normal(0, 2)
            humidity = 50 + 20 * np.sin(2 * np.pi * date.hour / 24) + np.random.normal(0, 5)
            
            data.append({
                'timestamp': date,
                'active_power': round(active_power, 3),
                'reactive_power': round(reactive_power, 3),
                'voltage': round(voltage, 1),
                'temperature': round(temperature, 1),
                'humidity': round(humidity, 1)
            })
        
        return pd.DataFrame(data)
    
    def generate_forecast_data(self, historical_data, hours=24):
        """Генерация тестовых прогнозов на основе исторических данных"""
        if historical_data.empty:
            return pd.DataFrame()
        
        last_date = historical_data['timestamp'].max()
        forecast_dates = pd.date_range(
            last_date + timedelta(hours=1), 
            periods=hours, 
            freq='H'
        )
        
        forecasts = []
        
        for date in forecast_dates:
            # Берем аналогичный час из исторических данных для паттерна
            similar_hour_data = historical_data[
                historical_data['timestamp'].dt.hour == date.hour
            ]
            
            if len(similar_hour_data) > 0:
                base_power = similar_hour_data['active_power'].mean()
            else:
                base_power = 1.5
            
            # Добавляем сезонные корректировки
            season = self.get_season(date.month)
            season_factor = {
                'winter': 1.1,
                'spring': 0.9,
                'summer': 1.2,
                'autumn': 1.0
            }[season]
            
            predicted_power = base_power * season_factor + np.random.normal(0, 0.1)
            predicted_power = max(predicted_power, 0.1)
            
            # Доверительный интервал
            confidence = predicted_power * 0.15
            
            forecasts.append({
                'forecast_timestamp': date,
                'predicted_power': round(predicted_power, 3),
                'confidence_low': round(predicted_power - confidence, 3),
                'confidence_high': round(predicted_power + confidence, 3),
                'model_version': 'test_v1'
            })
        
        return pd.DataFrame(forecasts)