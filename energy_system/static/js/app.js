// EnergyForecast - Основной JavaScript файл

class EnergyForecastApp {
    constructor() {
        this.baseUrl = '';
        this.currentPage = 1;
        this.charts = {};
        this.init();
    }

    init() {
        console.log('🔮 EnergyForecast App Initialized');
        this.setupEventListeners();
        this.loadSystemStatus();
        this.startAutoRefresh();
    }

    setupEventListeners() {
        // Глобальные обработчики событий
        document.addEventListener('click', this.handleGlobalClick.bind(this));
        
        // Обработчики для кнопок обновления
        const refreshButtons = document.querySelectorAll('[data-action="refresh"]');
        refreshButtons.forEach(btn => {
            btn.addEventListener('click', this.refreshData.bind(this));
        });

        // Обработчики для экспорта данных
        const exportButtons = document.querySelectorAll('[data-action="export"]');
        exportButtons.forEach(btn => {
            btn.addEventListener('click', this.exportData.bind(this));
        });
    }

    async loadSystemStatus() {
        try {
            const response = await fetch('/api/system-status');
            const data = await response.json();
            
            if (data.success) {
                this.updateSystemStatus(data.status);
            }
        } catch (error) {
            console.error('Error loading system status:', error);
        }
    }

    updateSystemStatus(status) {
        const statusElement = document.getElementById('system-status');
        if (statusElement) {
            const isHealthy = status.database && status.model;
            
            statusElement.className = `badge ${isHealthy ? 'bg-success' : 'bg-warning'}`;
            statusElement.textContent = isHealthy ? '🟢 Система активна' : '🟡 Требует внимания';
            
            // Добавляем дополнительную информацию при наведении
            statusElement.title = `База данных: ${status.database ? '✅' : '❌'}, Модель: ${status.model ? '✅' : '❌'}`;
        }
    }

    async refreshData() {
        // Показываем индикатор загрузки
        this.showLoading();
        
        try {
            // Перезагружаем текущую страницу
            window.location.reload();
        } catch (error) {
            console.error('Error refreshing data:', error);
            this.showError('Ошибка обновления данных');
        } finally {
            this.hideLoading();
        }
    }

    async exportData(format = 'csv') {
        try {
            const response = await fetch(`/api/export-data?format=${format}`);
            
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.style.display = 'none';
                a.href = url;
                a.download = `energy_export_${new Date().toISOString().split('T')[0]}.${format}`;
                
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
                
                this.showSuccess('Данные успешно экспортированы');
            } else {
                throw new Error('Export failed');
            }
        } catch (error) {
            console.error('Error exporting data:', error);
            this.showError('Ошибка экспорта данных');
        }
    }

    handleGlobalClick(event) {
        const target = event.target;
        
        // Обработка кнопок с data-action атрибутами
        if (target.dataset.action) {
            event.preventDefault();
            this.handleAction(target.dataset.action, target.dataset);
        }
        
        // Обработка ссылок с подтверждением
        if (target.dataset.confirm) {
            if (!confirm(target.dataset.confirm)) {
                event.preventDefault();
            }
        }
    }

    handleAction(action, data) {
        switch (action) {
            case 'train-model':
                this.trainModel(data);
                break;
            case 'generate-data':
                this.generateData(data);
                break;
            case 'create-forecast':
                this.createForecast(data);
                break;
            case 'delete-record':
                this.deleteRecord(data);
                break;
            default:
                console.warn('Unknown action:', action);
        }
    }

    async trainModel(params = {}) {
        try {
            const response = await fetch('/api/train', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(params)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess(`Модель обучена! R²: ${result.metrics.r2_score.toFixed(4)}`);
                this.refreshData();
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('Error training model:', error);
            this.showError('Ошибка обучения модели: ' + error.message);
        }
    }

    async generateData(params = {}) {
        try {
            const response = await fetch('/api/generate-data', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(params)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess(`Данные сгенерированы! Записей: ${result.records_generated}`);
                this.refreshData();
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('Error generating data:', error);
            this.showError('Ошибка генерации данных: ' + error.message);
        }
    }

    async createForecast(params = {}) {
        try {
            const response = await fetch('/api/forecast', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(params)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess(`Прогноз создан! Записей: ${result.forecasts_count}`);
                this.refreshData();
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('Error creating forecast:', error);
            this.showError('Ошибка создания прогноза: ' + error.message);
        }
    }

    async deleteRecord(data) {
        if (!confirm('Вы уверены, что хотите удалить эту запись?')) {
            return;
        }

        try {
            const response = await fetch(`/api/energy-data/${data.id}`, {
                method: 'DELETE'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess('Запись удалена');
                this.refreshData();
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('Error deleting record:', error);
            this.showError('Ошибка удаления записи: ' + error.message);
        }
    }

    // Утилиты для уведомлений
    showSuccess(message) {
        this.showNotification(message, 'success');
    }

    showError(message) {
        this.showNotification(message, 'danger');
    }

    showWarning(message) {
        this.showNotification(message, 'warning');
    }

    showInfo(message) {
        this.showNotification(message, 'info');
    }

    showNotification(message, type = 'info') {
        // Создаем элемент уведомления
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        // Добавляем в контейнер для уведомлений или создаем его
        let container = document.getElementById('notifications-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notifications-container';
            container.className = 'position-fixed top-0 end-0 p-3';
            container.style.zIndex = '9999';
            document.body.appendChild(container);
        }
        
        container.appendChild(alert);
        
        // Автоматически удаляем через 5 секунд
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, 5000);
    }

    showLoading() {
        // Создаем индикатор загрузки
        const loader = document.createElement('div');
        loader.id = 'global-loader';
        loader.className = 'position-fixed top-0 start-0 w-100 h-100 d-flex justify-content-center align-items-center';
        loader.style.backgroundColor = 'rgba(255, 255, 255, 0.8)';
        loader.style.zIndex = '9999';
        loader.innerHTML = `
            <div class="text-center">
                <div class="loading-spinner" style="width: 40px; height: 40px;"></div>
                <p class="mt-2 text-muted">Загрузка...</p>
            </div>
        `;
        
        document.body.appendChild(loader);
    }

    hideLoading() {
        const loader = document.getElementById('global-loader');
        if (loader) {
            loader.remove();
        }
    }

    startAutoRefresh() {
        // Автоматическое обновление каждые 5 минут
        setInterval(() => {
            this.loadSystemStatus();
        }, 300000); // 5 минут
    }

    // Утилиты для работы с датами
    formatDate(date) {
        return new Date(date).toLocaleString('ru-RU');
    }

    formatTime(date) {
        return new Date(date).toLocaleTimeString('ru-RU', {
            hour: '2-digit',
            minute: '2-digit'
        });
    }

    // Утилиты для форматирования чисел
    formatNumber(number, decimals = 3) {
        return parseFloat(number).toFixed(decimals);
    }

    formatPower(power) {
        return this.formatNumber(power) + ' кВт';
    }

    formatVoltage(voltage) {
        return this.formatNumber(voltage, 1) + ' В';
    }
}

// Утилиты для работы с графиками
class ChartManager {
    static createConsumptionChart(canvasId, data) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Потребление (кВт)',
                        data: data.consumption,
                        borderColor: 'rgb(54, 162, 235)',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        tension: 0.4,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: 'Потребление электроэнергии'
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Время'
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Мощность (кВт)'
                        }
                    }
                }
            }
        });
    }

    static createForecastChart(canvasId, data) {
        const ctx = document.getElementById(canvasId).getContext('2d');
        
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Прогноз (кВт)',
                        data: data.forecast,
                        borderColor: 'rgb(255, 99, 132)',
                        backgroundColor: 'rgba(255, 99, 132, 0.1)',
                        borderDash: [5, 5],
                        tension: 0.4,
                        fill: false
                    },
                    {
                        label: 'Доверительный интервал',
                        data: data.confidence_high,
                        borderColor: 'rgb(255, 99, 132)',
                        backgroundColor: 'rgba(255, 99, 132, 0.1)',
                        borderDash: [5, 5],
                        tension: 0.4,
                        fill: '+1'
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: 'Прогноз потребления'
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Время'
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Мощность (кВт)'
                        }
                    }
                }
            }
        });
    }
}

// Инициализация приложения при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    window.energyApp = new EnergyForecastApp();
});

// Глобальные функции для обратной совместимости
async function globalTrainModel() {
    if (window.energyApp) {
        await window.energyApp.trainModel();
    }
}

async function globalGenerateData() {
    if (window.energyApp) {
        await window.energyApp.generateData();
    }
}

async function globalCreateForecast() {
    if (window.energyApp) {
        await window.energyApp.createForecast();
    }
}

function globalRefreshData() {
    if (window.energyApp) {
        window.energyApp.refreshData();
    }
}