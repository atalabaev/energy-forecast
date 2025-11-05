import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

def format_timestamp(dt):
    """Форматирование временной метки"""
    if isinstance(dt, str):
        dt = pd.to_datetime(dt)
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def safe_float(value, default=0.0):
    """Безопасное преобразование в float"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def calculate_statistics(df, column='active_power'):
    """Расчет статистик для данных"""
    if df.empty or column not in df.columns:
        return {}
    
    values = df[column].dropna()
    if len(values) == 0:
        return {}
    
    return {
        'mean': round(values.mean(), 3),
        'median': round(values.median(), 3),
        'std': round(values.std(), 3),
        'min': round(values.min(), 3),
        'max': round(values.max(), 3),
        'count': len(values)
    }

def prepare_chart_data(history_df, forecast_df=None):
    """Подготовка данных для графиков"""
    chart_data = {
        'history': [],
        'forecast': []
    }
    
    # Исторические данные
    for _, row in history_df.tail(100).iterrows():  # Последние 100 точек
        chart_data['history'].append({
            'timestamp': format_timestamp(row['timestamp']),
            'power': safe_float(row['active_power']),
            'voltage': safe_float(row.get('voltage', 0)),
            'temperature': safe_float(row.get('temperature', 0))
        })
    
    # Прогнозы
    if forecast_df is not None and not forecast_df.empty:
        for _, row in forecast_df.iterrows():
            timestamp_key = 'forecast_timestamp' if 'forecast_timestamp' in row else 'timestamp'
            chart_data['forecast'].append({
                'timestamp': format_timestamp(row[timestamp_key]),
                'power': safe_float(row['predicted_power']),
                'confidence_low': safe_float(row.get('confidence_low', 0)),
                'confidence_high': safe_float(row.get('confidence_high', 0))
            })
    
    return chart_data

def validate_energy_data(data_dict):
    """Валидация данных энергопотребления"""
    required_fields = ['timestamp', 'active_power']
    
    for field in required_fields:
        if field not in data_dict:
            return False, f"Missing required field: {field}"
    
    # Валидация значений
    try:
        power = safe_float(data_dict['active_power'])
        if power < 0 or power > 10:  # Реалистичные пределы
            return False, "Active power out of realistic range"
        
        if 'voltage' in data_dict:
            voltage = safe_float(data_dict['voltage'])
            if voltage < 100 or voltage > 300:
                return False, "Voltage out of realistic range"
        
        if 'temperature' in data_dict:
            temp = safe_float(data_dict['temperature'])
            if temp < -50 or temp > 50:
                return False, "Temperature out of realistic range"
                
    except Exception as e:
        return False, f"Validation error: {str(e)}"
    
    return True, "Data is valid"

def generate_time_ranges():
    """Генерация временных диапазонов для фильтрации"""
    now = datetime.now()
    return {
        'last_24_hours': now - timedelta(hours=24),
        'last_7_days': now - timedelta(days=7),
        'last_30_days': now - timedelta(days=30),
        'last_90_days': now - timedelta(days=90)
    }

def format_metrics_for_display(metrics_dict):
    """Форматирование метрик для отображения"""
    if not metrics_dict:
        return "Метрики недоступны"
    
    formatted = []
    if 'r2_score' in metrics_dict:
        formatted.append(f"R²: {metrics_dict['r2_score']:.4f}")
    if 'mae_score' in metrics_dict:
        formatted.append(f"MAE: {metrics_dict['mae_score']:.4f}")
    if 'rmse_score' in metrics_dict:
        formatted.append(f"RMSE: {metrics_dict['rmse_score']:.4f}")
    
    return " | ".join(formatted) if formatted else "Нет данных"