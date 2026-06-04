const searchForm = document.getElementById("search-form");
const cityInput = document.getElementById("city-input");
const searchBtn = document.getElementById("search-btn");
const errorMessage = document.getElementById("error-message");
const weatherResults = document.getElementById("weather-results");
const welcomeState = document.getElementById("welcome-state");
const historyList = document.getElementById("history-list");

const elements = {
    cityName: document.getElementById("city-name"),
    countryName: document.getElementById("country-name"),
    weatherIcon: document.getElementById("weather-icon"),
    weatherDescription: document.getElementById("weather-description"),
    temperature: document.getElementById("temperature"),
    feelsLike: document.getElementById("feels-like"),
    humidity: document.getElementById("humidity"),
    windSpeed: document.getElementById("wind-speed"),
    pressure: document.getElementById("pressure"),
    forecastGrid: document.getElementById("forecast-grid"),
};

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
}

function hideError() {
    errorMessage.classList.add("hidden");
}

function setLoading(isLoading) {
    searchBtn.disabled = isLoading;
    searchBtn.querySelector(".btn-text").classList.toggle("hidden", isLoading);
    searchBtn.querySelector(".btn-loader").classList.toggle("hidden", !isLoading);
}

function formatDate(dateStr) {
    const date = new Date(dateStr + "T12:00:00");
    return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function renderWeather(data) {
    elements.cityName.textContent = data.city;
    elements.countryName.textContent = data.country || "";
    elements.weatherIcon.src = data.icon_url;
    elements.weatherIcon.alt = data.description;
    elements.weatherDescription.textContent = data.description;
    elements.temperature.textContent = data.temperature;
    elements.feelsLike.textContent = data.feels_like;
    elements.humidity.textContent = `${data.humidity}%`;
    elements.windSpeed.textContent = `${data.wind_speed} m/s`;
    elements.pressure.textContent = `${data.pressure} hPa`;

    elements.forecastGrid.innerHTML = "";

    if (data.forecast && data.forecast.length > 0) {
        data.forecast.forEach((day) => {
            const card = document.createElement("article");
            card.className = "forecast-card";
            card.innerHTML = `
                <p class="forecast-day">${day.day_name}</p>
                <p class="forecast-date">${formatDate(day.date)}</p>
                <img src="${day.icon_url}" alt="${day.description}">
                <p class="forecast-desc">${day.description}</p>
                <p class="forecast-temps">
                    <span class="high">${day.temp_max}&deg;</span>
                    <span class="low">${day.temp_min}&deg;</span>
                </p>
            `;
            elements.forecastGrid.appendChild(card);
        });
    } else {
        elements.forecastGrid.innerHTML =
            '<p class="history-empty">Forecast data unavailable</p>';
    }

    welcomeState.classList.add("hidden");
    weatherResults.classList.remove("hidden");

    const demoNotice = document.getElementById("demo-notice");
    const apiHint = document.getElementById("api-hint");
    if (demoNotice) {
        if (data.demo && data.demo_message) {
            demoNotice.textContent = data.demo_message;
            demoNotice.classList.remove("hidden");
        } else {
            demoNotice.classList.add("hidden");
        }
    }
    if (apiHint && !data.demo) {
        apiHint.classList.add("hidden");
    }
}

async function fetchWeather(city) {
    hideError();
    setLoading(true);

    try {
        const response = await fetch(
            `/api/weather?city=${encodeURIComponent(city)}`
        );
        const data = await response.json();

        if (!response.ok) {
            showError(data.error || "Something went wrong. Please try again.");
            if (data.code === "invalid_api_key") {
                const hint = document.getElementById("api-hint");
                if (hint) hint.classList.remove("hidden");
            }
            return;
        }

        renderWeather(data);
        loadHistory();
    } catch {
        showError("Network error. Please check your connection and try again.");
    } finally {
        setLoading(false);
    }
}

async function loadHistory() {
    try {
        const response = await fetch("/api/history");
        const data = await response.json();
        const history = data.history || [];

        if (history.length === 0) {
            historyList.innerHTML =
                '<li class="history-empty">No recent searches yet</li>';
            return;
        }

        historyList.innerHTML = history
            .map(
                (item) => `
            <li>
                <button type="button" data-city="${escapeHtml(item.city)}">
                    ${escapeHtml(item.city)}
                    <span>${escapeHtml(item.search_time)}</span>
                </button>
            </li>
        `
            )
            .join("");

        historyList.querySelectorAll("button").forEach((btn) => {
            btn.addEventListener("click", () => {
                const city = btn.dataset.city;
                cityInput.value = city;
                fetchWeather(city);
            });
        });
    } catch {
        historyList.innerHTML =
            '<li class="history-empty">Could not load history</li>';
    }
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

if (searchForm) {
    searchForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const city = cityInput.value.trim();
        if (city) {
            fetchWeather(city);
        }
    });

    loadHistory();
    checkApiStatus();

    const params = new URLSearchParams(window.location.search);
    const cityFromUrl = params.get("city");
    if (cityFromUrl) {
        cityInput.value = cityFromUrl;
        fetchWeather(cityFromUrl);
    }
}

async function checkApiStatus() {
    const hint = document.getElementById("api-hint");
    const demoNotice = document.getElementById("demo-notice");
    if (!hint) return;

    try {
        const res = await fetch("/api/health");
        const data = await res.json();
        if (data.demo_mode) {
            hint.classList.remove("hidden");
            if (demoNotice) {
                demoNotice.textContent =
                    "Demo mode: searches show sample weather. Add an API key in .env for live data.";
                demoNotice.classList.remove("hidden");
            }
        }
    } catch {
        /* ignore */
    }
}
