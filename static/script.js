// Configuration
const CONFIG = {
    API_ENDPOINT: '/api/status',
    POLL_INTERVAL: 1000,
    TIMEOUT: 5000,
    MAX_RETRIES: 3,
};

// State
let appState = {
    isOnline: false,
    previousPeopleCount: 0,
    currentPeopleCount: 0,
    lastUpdateTime: null,
    startTime: Date.now(),
    retryCount: 0,
    pollInterval: null,
};

// DOM Elements
const DOM = {
    peopleCount: document.getElementById('peopleCount'),
    counterChange: document.getElementById('counterChange'),
    riskLevel: document.getElementById('riskLevel'),
    riskIndicator: document.getElementById('riskIndicator'),
    riskDescription: document.getElementById('riskDescription'),
    densityGauge: document.getElementById('densityGauge'),
    densityPercentage: document.getElementById('densityPercentage'),
    surgeBar: document.getElementById('surgeBar'),
    surgeGlow: document.getElementById('surgeGlow'),
    surgePercentage: document.getElementById('surgePercentage'),
    statusIndicator: document.getElementById('statusIndicator'),
    statusText: document.getElementById('statusText'),
    systemStatus: document.getElementById('systemStatus'),
    currentTime: document.getElementById('currentTime'),
    lastUpdate: document.getElementById('lastUpdate'),
    uptime: document.getElementById('uptime'),
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 Dashboard Initialized');
    startPolling();
    updateTimeDisplay();
    setInterval(updateTimeDisplay, 1000);
    updateUptime();
    setInterval(updateUptime, 1000);
});

// Polling
function startPolling() {
    if (appState.pollInterval) {
        clearInterval(appState.pollInterval);
    }
    fetchStatus();
    appState.pollInterval = setInterval(fetchStatus, CONFIG.POLL_INTERVAL);
}

async function fetchStatus() {
    try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), CONFIG.TIMEOUT);
        
        const response = await fetch(CONFIG.API_ENDPOINT, {
            method: 'GET',
            headers: {'Content-Type': 'application/json'},
            signal: controller.signal,
        });
        
        clearTimeout(timeoutId);
        
        if (!response.ok) {
            throw new Error(`API Error: ${response.status}`);
        }
        
        const data = await response.json();
        appState.retryCount = 0;
        updateAppState(data);
        updateUI(data);
        setOnlineStatus(true);
        
    } catch (error) {
        console.error('❌ Error:', error);
        appState.retryCount++;
        if (appState.retryCount >= CONFIG.MAX_RETRIES) {
            setOnlineStatus(false);
        }
    }
}

// State Updates
function updateAppState(data) {
    appState.previousPeopleCount = appState.currentPeopleCount;
    appState.currentPeopleCount = data.people_count || 0;
    appState.lastUpdateTime = new Date(data.timestamp);
}

function updateUI(data) {
    updatePeopleCounter(data.people_count);
    updateDensityGauge(data.density);
    updateRiskLevel(data.risk_level);
    updateSurgeBar(data.surge_score);
    updateLastUpdateTime();
    updateSystemStatus(true);
}

// UI Updates
function updatePeopleCounter(count) {
    const currentCount = parseInt(DOM.peopleCount.textContent);
    
    if (currentCount !== count) {
        DOM.peopleCount.classList.remove('updating');
        void DOM.peopleCount.offsetWidth;
        DOM.peopleCount.classList.add('updating');
        DOM.peopleCount.textContent = count;
        
        const change = count - appState.previousPeopleCount;
        showCounterChange(change);
    }
}

function showCounterChange(change) {
    if (change === 0) {
        DOM.counterChange.textContent = '';
        DOM.counterChange.className = '';
        return;
    }
    
    const symbol = change > 0 ? '↑ +' : '↓ ';
    DOM.counterChange.textContent = `${symbol}${Math.abs(change)} persons`;
    DOM.counterChange.className = change > 0 ? 'counter-change increase' : 'counter-change decrease';
}

function updateDensityGauge(density) {
    density = Math.max(0, Math.min(100, density));
    DOM.densityPercentage.textContent = `${Math.round(density)}%`;
    
    const circumference = 565.48;
    const offset = circumference - (density / 100) * circumference;
    DOM.densityGauge.style.strokeDashoffset = offset;
}

function updateRiskLevel(riskLevel) {
    riskLevel = String(riskLevel).toUpperCase();
    DOM.riskLevel.className = 'risk-level';
    
    switch (riskLevel) {
        case 'LOW':
            DOM.riskLevel.classList.add('low');
            DOM.riskDescription.textContent = '✓ Environment is safe. No immediate threats detected.';
            break;
        case 'MEDIUM':
            DOM.riskLevel.classList.add('medium');
            DOM.riskDescription.textContent = '⚠ Moderate crowd density. Monitor situation closely.';
            break;
        case 'HIGH':
            DOM.riskLevel.classList.add('high');
            DOM.riskDescription.textContent = '⛔ High-risk situation! Immediate intervention required.';
            break;
        default:
            DOM.riskLevel.classList.add('low');
            DOM.riskDescription.textContent = 'Status unknown.';
    }
    
    DOM.riskLevel.textContent = riskLevel;
}

function updateSurgeBar(surgeScore) {
    surgeScore = Math.max(0, Math.min(100, surgeScore));
    DOM.surgePercentage.textContent = `${Math.round(surgeScore)}%`;
    DOM.surgeBar.style.width = `${surgeScore}%`;
    DOM.surgeGlow.style.width = `${surgeScore}%`;
}

function updateLastUpdateTime() {
    if (appState.lastUpdateTime) {
        const time = appState.lastUpdateTime.toLocaleTimeString();
        DOM.lastUpdate.textContent = time;
    }
}

function updateSystemStatus(isOnline) {
    if (isOnline) {
        DOM.systemStatus.textContent = '✓ ONLINE';
        DOM.systemStatus.style.color = 'var(--neon-green)';
    } else {
        DOM.systemStatus.textContent = '✕ OFFLINE';
        DOM.systemStatus.style.color = 'var(--neon-red)';
    }
}

// Status Management
function setOnlineStatus(isOnline) {
    if (appState.isOnline === isOnline) return;
    
    appState.isOnline = isOnline;
    
    if (isOnline) {
        DOM.statusIndicator.classList.remove('offline');
        DOM.statusText.textContent = 'ONLINE';
        console.log('✅ ONLINE');
    } else {
        DOM.statusIndicator.classList.add('offline');
        DOM.statusText.textContent = 'OFFLINE';
        console.log('⚠️ OFFLINE');
    }
    
    updateSystemStatus(isOnline);
}

// Time Display
function updateTimeDisplay() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('en-US', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
    });
    DOM.currentTime.textContent = timeString;
}

function updateUptime() {
    const elapsed = Math.floor((Date.now() - appState.startTime) / 1000);
    const hours = String(Math.floor(elapsed / 3600)).padStart(2, '0');
    const minutes = String(Math.floor((elapsed % 3600) / 60)).padStart(2, '0');
    const seconds = String(elapsed % 60).padStart(2, '0');
    DOM.uptime.textContent = `${hours}:${minutes}:${seconds}`;
}

// Error Handlers
window.addEventListener('error', (event) => {
    console.error('🔴 Error:', event.error);
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('🔴 Unhandled Promise:', event.reason);
});

// Console
console.log('%c🎯 Crowd Management System', 'color: #00d4ff; font-size: 16px; font-weight: bold;');
console.log('%cDashboard Ready ✓', 'color: #00ff88; font-size: 12px;');