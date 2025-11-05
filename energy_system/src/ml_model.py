import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
import joblib
from datetime import datetime
import os
from config import config

class EnergyModel:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_columns = []
        self.is_trained = False
    
    def create_features(self, df):
        """Создание признаков для временного ряда"""
        data = df.copy()
        
        # Сортируем по времени
        data = data.sort_values('timestamp').reset_index(drop=True)
        
        # Временные признаки
        data['hour'] = data['timestamp'].dt.hour
        data['day_of_week'] = data['timestamp'].dt.dayofweek
        data['month'] = data['timestamp'].dt.month
        data['is_weekend'] = (data['day_of_week'] >= 5).astype(int)
        
        # Циклические признаки времени
        data['hour_sin'] = np.sin(2 * np.pi * data['hour'] / 24)
        data['hour_cos'] = np.cos(2 * np.pi * data['hour'] / 24)
        data['day_sin'] = np.sin(2 * np.pi * data['day_of_week'] / 7)
        data['day_cos'] = np.cos(2 * np.pi * data['day_of_week'] / 7)
        
        # Периоды дня
        data['is_night'] = ((data['hour'] >= 0) & (data['hour'] <= 6)).astype(int)
        data['is_morning_peak'] = ((data['hour'] >= 7) & (data['hour'] <= 10)).astype(int)
        data['is_evening_peak'] = ((data['hour'] >= 17) & (data['hour'] <= 21)).astype(int)
        data['is_work_hours'] = ((data['hour'] >= 9) & (data['hour'] <= 18)).astype(int)
        
        # Лаговые признаки
        for lag in [1, 2, 3, 24, 48]:  # 1ч, 2ч, 3ч, 1д, 2д
            data[f'lag_{lag}'] = data['active_power'].shift(lag)
        
        # Скользящие статистики
        for window in [6, 12, 24]:  # 6ч, 12ч, 24ч
            data[f'rolling_mean_{window}'] = data['active_power'].shift(1).rolling(
                window=window, min_periods=1
            ).mean()
            data[f'rolling_std_{window}'] = data['active_power'].shift(1).rolling(
                window=window, min_periods=1
            ).std()
        
        # Производные признаки
        if 'temperature' in data.columns and 'humidity' in data.columns:
            data['temp_humidity_interaction'] = data['temperature'] * data['humidity'] / 100
        
        # Взаимодействие напряжения и мощности
        if 'voltage' in data.columns:
            data['power_voltage_ratio'] = data['active_power'] / data['voltage']
        
        # Удаляем строки с NaN (из-за лагов)
        initial_size = len(data)
        data = data.dropna()
        final_size = len(data)
        
        print(f"📊 Создано признаков. Удалено {initial_size - final_size} строк с NaN")
        
        return data
    
    def prepare_training_data(self, df):
        """Подготовка данных для обучения"""
        print("🛠️ Подготавливаю данные для обучения...")
        
        # Создаем признаки
        featured_data = self.create_features(df)
        
        # Определяем признаки (исключаем временные метки и целевую переменную)
        exclude_columns = ['timestamp', 'created_at', 'active_power']
        self.feature_columns = [
            col for col in featured_data.columns 
            if col not in exclude_columns and not col.startswith('Unnamed')
        ]
        
        print(f"🎯 Используется {len(self.feature_columns)} признаков:")
        for i, feature in enumerate(self.feature_columns[:10]):
            print(f"   {i+1}. {feature}")
        if len(self.feature_columns) > 10:
            print(f"   ... и еще {len(self.feature_columns) - 10} признаков")
        
        # Разделяем на признаки и целевую переменную
        X = featured_data[self.feature_columns]
        y = featured_data['active_power']
        
        return X, y, featured_data
    
    def train(self, df, test_size=0.2):
        """Обучение модели"""
        print("🤖 Начинаю обучение модели...")
        
        # Подготавливаем данные
        X, y, featured_data = self.prepare_training_data(df)
        
        if len(X) == 0:
            print(" Недостаточно данных для обучения")
            return None
        
        # Разделяем на обучающую и тестовую выборки
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, shuffle=False
        )
        
        print(f" Обучающая выборка: {X_train.shape[0]} записей")
        print(f" Тестовая выборка: {X_test.shape[0]} записей")
        
        # Масштабируем признаки
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Создаем и обучаем модель
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        
        self.model.fit(X_train_scaled, y_train)
        self.is_trained = True
        
        # Оценка модели
        y_pred_train = self.model.predict(X_train_scaled)
        y_pred_test = self.model.predict(X_test_scaled)
        
        # Метрики
        train_metrics = self._calculate_metrics(y_train, y_pred_train)
        test_metrics = self._calculate_metrics(y_test, y_pred_test)
        
        print("Результаты обучения:")
        print(f"   Обучающая выборка - R²: {train_metrics['r2']:.4f}, MAE: {train_metrics['mae']:.4f}")
        print(f"   Тестовая выборка - R²: {test_metrics['r2']:.4f}, MAE: {test_metrics['mae']:.4f}")
        
        # Важность признаков
        self._analyze_feature_importance(X_train)
        
        # Сохраняем модель
        self.save_model()
        
        # Возвращаем метрики для сохранения в БД
        return {
            'model_name': 'RandomForest',
            'r2_score': test_metrics['r2'],
            'mae_score': test_metrics['mae'],
            'rmse_score': test_metrics['rmse'],
            'training_date': datetime.now().isoformat(),
            'features_used': ', '.join(self.feature_columns[:10]) + '...'
        }
    
    def _calculate_metrics(self, y_true, y_pred):
        """Расчет метрик качества"""
        return {
            'mae': mean_absolute_error(y_true, y_pred),
            'mse': mean_squared_error(y_true, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
            'r2': r2_score(y_true, y_pred)
        }
    
    def _analyze_feature_importance(self, X):
        """Анализ важности признаков"""
        if hasattr(self.model, 'feature_importances_'):
            importance_df = pd.DataFrame({
                'feature': self.feature_columns,
                'importance': self.model.feature_importances_
            }).sort_values('importance', ascending=False)
            
            print("🏆 Топ-10 важных признаков:")
            for i, row in importance_df.head(10).iterrows():
                print(f"   {row['feature']}: {row['importance']:.4f}")
    
    def predict(self, df):
        """Предсказание на новых данных"""
        if not self.is_trained:
            print(" Модель не обучена")
            return None
        
        # Создаем признаки
        featured_data = self.create_features(df)
        
        if len(featured_data) == 0:
            print(" Недостаточно данных для предсказания")
            return None
        
        # Подготавливаем признаки
        X = featured_data[self.feature_columns]
        X_scaled = self.scaler.transform(X)
        
        # Предсказание
        predictions = self.model.predict(X_scaled)
        
        # Доверительные интервалы (упрощенно)
        confidence = predictions * 0.1  # 10% от предсказания
        
        results = []
        for i, (idx, row) in enumerate(featured_data.iterrows()):
            results.append({
                'timestamp': row['timestamp'],
                'predicted_power': float(predictions[i]),
                'confidence_low': float(predictions[i] - confidence[i]),
                'confidence_high': float(predictions[i] + confidence[i]),
                'model_version': 'rf_v1'
            })
        
        return pd.DataFrame(results)
    
    def save_model(self):
        """Сохранение модели"""
        if self.model is None:
            print(" Нет модели для сохранения")
            return False
        
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_columns': self.feature_columns,
            'is_trained': self.is_trained,
            'trained_at': datetime.now()
        }
        
        try:
            joblib.dump(model_data, config.MODEL_PATH)
            print(f"Модель сохранена: {config.MODEL_PATH}")
            return True
        except Exception as e:
            print(f"Ошибка сохранения модели: {e}")
            return False
    
    def load_model(self):
        """Загрузка модели"""
        try:
            if not os.path.exists(config.MODEL_PATH):
                print(" Файл модели не найден")
                return False
            
            model_data = joblib.load(config.MODEL_PATH)
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.feature_columns = model_data['feature_columns']
            self.is_trained = model_data['is_trained']
            
            print(f" Модель загружена: {config.MODEL_PATH}")
            return True
            
        except Exception as e:
            print(f" Ошибка загрузки модели: {e}")
            return False
    
    def make_forecast(self, historical_data, hours=24):
        """Создание прогноза на будущее"""
        if not self.is_trained:
            print(" Модель не обучена, пытаюсь загрузить...")
            if not self.load_model():
                print(" Не удалось загрузить модель")
                return None
        
        print(f"🔮 Создаю прогноз на {hours} часов...")
        
        # Берем последние данные для инициализации
        lookback_hours = max(48, hours * 2)  # Достаточно данных для лагов
        recent_data = historical_data.tail(lookback_hours).copy()
        
        forecasts = []
        current_data = recent_data.copy()
        
        for i in range(hours):
            # Создаем новую временную метку
            last_time = current_data['timestamp'].iloc[-1]
            new_time = last_time + pd.Timedelta(hours=1)
            
            # Подготавливаем данные для предсказания
            prediction_df = self._prepare_prediction_data(current_data, new_time)
            
            if prediction_df is None or len(prediction_df) == 0:
                print(f" Не удалось подготовить данные для шага {i+1}")
                break
            
            # Делаем предсказание
            prediction_result = self.predict(prediction_df)
            
            if prediction_result is not None and len(prediction_result) > 0:
                forecast = prediction_result.iloc[0].copy()
                forecast['forecast_timestamp'] = new_time
                forecasts.append(forecast)
                
                # Добавляем предсказание в историю для следующих итераций
                new_row = current_data.iloc[-1].copy()
                new_row['timestamp'] = new_time
                new_row['active_power'] = forecast['predicted_power']
                current_data = pd.concat([current_data, pd.DataFrame([new_row])], ignore_index=True)
            else:
                print(f" Не удалось получить предсказание для шага {i+1}")
                break
        
        return pd.DataFrame(forecasts) if forecasts else None
    
    def _prepare_prediction_data(self, data, new_time):
        """Подготовка данных для прогнозирования"""
        try:
            # Создаем новую строку с обновленным временем
            last_row = data.iloc[-1].copy()
            last_row['timestamp'] = new_time
            
            # Обновляем временные признаки
            last_row['hour'] = new_time.hour
            last_row['day_of_week'] = new_time.weekday()
            last_row['month'] = new_time.month
            last_row['is_weekend'] = 1 if new_time.weekday() >= 5 else 0
            
            # Обновляем циклические признаки
            last_row['hour_sin'] = np.sin(2 * np.pi * last_row['hour'] / 24)
            last_row['hour_cos'] = np.cos(2 * np.pi * last_row['hour'] / 24)
            last_row['day_sin'] = np.sin(2 * np.pi * last_row['day_of_week'] / 7)
            last_row['day_cos'] = np.cos(2 * np.pi * last_row['day_of_week'] / 7)
            
            # Обновляем периоды дня
            last_row['is_night'] = 1 if (last_row['hour'] >= 0 and last_row['hour'] <= 6) else 0
            last_row['is_morning_peak'] = 1 if (last_row['hour'] >= 7 and last_row['hour'] <= 10) else 0
            last_row['is_evening_peak'] = 1 if (last_row['hour'] >= 17 and last_row['hour'] <= 21) else 0
            last_row['is_work_hours'] = 1 if (last_row['hour'] >= 9 and last_row['hour'] <= 18) else 0
            
            # Добавляем новую строку к данным
            new_data = pd.concat([data, pd.DataFrame([last_row])], ignore_index=True)
            
            # Создаем признаки для расширенных данных
            featured_data = self.create_features(new_data)
            
            # Возвращаем только последнюю строку (для предсказания)
            return featured_data.tail(1)
            
        except Exception as e:
            print(f" Ошибка подготовки данных для прогноза: {e}")
            return None