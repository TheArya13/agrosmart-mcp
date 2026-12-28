import os
import httpx
from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

# AgroSmart MCP Sunucusu
mcp = FastMCP("AgroSmart - Akıllı Tarım MCP Asistanı")


@mcp.tool()
async def get_weather_forecast(latitude: float, longitude: float, days: int = 5) -> dict:
    """
    Verilen enlem ve boylam için Open-Meteo API üzerinden gerçek hava durumu tahmini getirir.
    Örnek: Adana (37.0, 35.32), Bingöl (38.88, 40.50), Diyarbakır (37.91, 40.23).
    """
    days = max(1, min(days, 7))
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
        "timezone": "Europe/Istanbul",
        "forecast_days": days,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    daily = data.get("daily", {})
    forecast = []
    dates = daily.get("time", [])
    for i, date in enumerate(dates):
        forecast.append({
            "tarih": date,
            "max_sicaklik_c": daily.get("temperature_2m_max", [None])[i],
            "min_sicaklik_c": daily.get("temperature_2m_min", [None])[i],
            "yagis_mm": daily.get("precipitation_sum", [None])[i],
            "yagis_olasiligi_yuzde": daily.get("precipitation_probability_max", [None])[i],
        })

    return {
        "konum": {"enlem": latitude, "boylam": longitude},
        "gun_sayisi": days,
        "tahmin": forecast,
    }


@mcp.tool()
async def get_soil_moisture(latitude: float, longitude: float) -> dict:
    """
    Verilen koordinatlar için anlık tahmini toprak nemi ve toprak sıcaklığı verilerini getirir.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "soil_temperature_0cm,soil_moisture_0_to_1cm,soil_moisture_1_to_3cm",
        "timezone": "Europe/Istanbul",
        "forecast_days": 1,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temp_0 = hourly.get("soil_temperature_0cm", [])
    moist_0_1 = hourly.get("soil_moisture_0_to_1cm", [])
    moist_1_3 = hourly.get("soil_moisture_1_to_3cm", [])

    son_saat = times[-1] if times else None
    nem_orani = round((moist_1_3[-1] or 0) * 100, 1) if moist_1_3 else None

    return {
        "konum": {"enlem": latitude, "boylam": longitude},
        "saat": son_saat,
        "toprak_sicakligi_c": temp_0[-1] if temp_0 else None,
        "yuzey_nemi_m3m3": moist_0_1[-1] if moist_0_1 else None,
        "kok_bolgesi_nemi_yuzde": nem_orani,
        "durum": "Su stresi riski" if (nem_orani is not None and nem_orani < 25) else "Normal",
    }


@mcp.tool()
async def calculate_irrigation_needs(
    crop_type: str,
    soil_moisture_percent: float,
    rain_probability_percent: float,
    area_decare: float = 10.0,
) -> dict:
    """
    Ürün tipi, mevcut toprak nemi (%) ve yağış olasılığına (%) göre sulama önerisi ve su miktarı hesaplar.
    """
    hedef_nem_tablosu = {
        "bugday": 30,
        "misir": 38,
        "pamuk": 35,
        "domates": 45,
        "biber": 42,
        "uzum": 28,
    }
    urun = crop_type.lower().strip()
    hedef = hedef_nem_tablosu.get(urun, 35)

    if rain_probability_percent >= 60:
        return {
            "urun": crop_type,
            "oneri": "Sulama Ertelensin",
            "sebep": f"Yağış olasılığı yüksek (%{rain_probability_percent}). Gereksiz su tüketimi önlendi.",
            "onerilen_su_mm": 0,
            "toplam_su_ton": 0,
        }

    eksik_nem = max(0.0, hedef - soil_moisture_percent)
    if eksik_nem <= 2:
        return {
            "urun": crop_type,
            "oneri": "Sulama Gerekmiyor",
            "sebep": f"Toprak nemi (%{soil_moisture_percent}) hedef değere (%{hedef}) yeterli düzeyde yakın.",
            "onerilen_su_mm": 0,
            "toplam_su_ton": 0,
        }

    onerilen_mm = round(eksik_nem * 1.2, 1)
    toplam_ton = round(onerilen_mm * area_decare, 1)

    return {
        "urun": crop_type,
        "alan_dekar": area_decare,
        "oneri": "Sulama Önerilir",
        "hedef_nem_yuzde": hedef,
        "mevcut_nem_yuzde": soil_moisture_percent,
        "onerilen_su_mm": onerilen_mm,
        "toplam_su_ton": toplam_ton,
        "tavsiye_zaman": "Sabah 06:00-09:00 veya akşam 18:00-20:00 (buharlaşma kaybını azaltmak için)",
    }


# --- WEB ARAYÜZÜ (Tarayıcıdan Açıldığında Görünür) ---

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AgroSmart – Akıllı Tarım MCP Asistanı</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-emerald-50/60 text-slate-800 min-h-screen">
  <header class="bg-emerald-900 text-white shadow-md">
    <div class="max-w-6xl mx-auto px-6 py-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight flex items-center gap-2">
          <span>🌱</span> AgroSmart – Akıllı Tarım MCP Asistanı
        </h1>
        <p class="text-emerald-200 text-sm mt-1">
          Open-Meteo Gerçek Zamanlı Veri Entegreli Claude MCP Sunucusu
        </p>
      </div>
      <div class="flex items-center gap-2 bg-emerald-800/80 border border-emerald-700 rounded-xl px-4 py-2 text-sm">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
        <span>MCP Sunucusu Aktif</span>
      </div>
    </div>
  </header>

  <main class="max-w-6xl mx-auto px-6 py-8 space-y-8">
    <!-- MCP Endpoint Kutusu -->
    <section class="bg-white rounded-2xl shadow-sm border border-emerald-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
      <div>
        <h2 class="text-sm font-semibold uppercase tracking-wider text-emerald-700">Claude / MCP Inspector Bağlantı Adresi</h2>
        <code id="mcpUrl" class="block mt-1 text-base font-mono bg-slate-100 text-slate-900 px-3 py-2 rounded-lg break-all">
          https://agrosmart-mcp.onrender.com/mcp
        </code>
      </div>
      <button onclick="copyUrl()" class="bg-emerald-600 hover:bg-emerald-700 text-white font-medium px-5 py-2.5 rounded-xl transition shrink-0">
        Linki Kopyala
      </button>
    </section>

    <!-- Canlı Test Paneli -->
    <section class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Hava Durumu -->
      <div class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 flex flex-col">
        <h3 class="text-lg font-bold text-slate-900">1. Hava Durumu Tahmini</h3>
        <p class="text-xs text-slate-500 font-mono mt-1">get_weather_forecast(lat, lon, days)</p>
        <div class="mt-4 space-y-3">
          <select id="cityWeather" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
            <option value="37.91,40.23">Diyarbakır (37.91, 40.23)</option>
            <option value="38.88,40.50">Bingöl (38.88, 40.50)</option>
            <option value="37.00,35.32">Adana (37.00, 35.32)</option>
            <option value="39.93,32.85">Ankara (39.93, 32.85)</option>
          </select>
          <button onclick="testWeather()" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-medium py-2 rounded-lg transition">
            Canlı Veriyi Getir
          </button>
        </div>
        <div id="weatherResult" class="mt-4 text-xs bg-slate-50 border border-slate-200 rounded-lg p-3 min-h-[120px] overflow-auto">
          Sonuç burada görünecek...
        </div>
      </div>

      <!-- Toprak Nemi -->
      <div class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 flex flex-col">
        <h3 class="text-lg font-bold text-slate-900">2. Toprak Nemi & Sıcaklığı</h3>
        <p class="text-xs text-slate-500 font-mono mt-1">get_soil_moisture(lat, lon)</p>
        <div class="mt-4 space-y-3">
          <select id="citySoil" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
            <option value="37.91,40.23">Diyarbakır (37.91, 40.23)</option>
            <option value="38.88,40.50">Bingöl (38.88, 40.50)</option>
            <option value="37.00,35.32">Adana (37.00, 35.32)</option>
            <option value="39.93,32.85">Ankara (39.93, 32.85)</option>
          </select>
          <button onclick="testSoil()" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-medium py-2 rounded-lg transition">
            Toprak Verisini Getir
          </button>
        </div>
        <div id="soilResult" class="mt-4 text-xs bg-slate-50 border border-slate-200 rounded-lg p-3 min-h-[120px] overflow-auto">
          Sonuç burada görünecek...
        </div>
      </div>

      <!-- Sulama Hesaplayıcı -->
      <div class="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 flex flex-col">
        <h3 class="text-lg font-bold text-slate-900">3. Sulama Karar Desteği</h3>
        <p class="text-xs text-slate-500 font-mono mt-1">calculate_irrigation_needs(...)</p>
        <div class="mt-4 space-y-2.5 text-sm">
          <select id="crop" class="w-full border border-slate-300 rounded-lg px-3 py-1.5">
            <option value="bugday">Buğday</option>
            <option value="misir">Mısır</option>
            <option value="pamuk">Pamuk</option>
            <option value="domates">Domates</option>
            <option value="biber">Biber</option>
            <option value="uzum">Üzüm</option>
          </select>
          <div class="grid grid-cols-2 gap-2">
            <input id="moisture" type="number" value="22" placeholder="Nem (%)" class="border border-slate-300 rounded-lg px-3 py-1.5" />
            <input id="rain" type="number" value="15" placeholder="Yağış (%)" class="border border-slate-300 rounded-lg px-3 py-1.5" />
          </div>
          <input id="area" type="number" value="10" placeholder="Alan (Dekar)" class="w-full border border-slate-300 rounded-lg px-3 py-1.5" />
          <button onclick="testIrrigation()" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-medium py-2 rounded-lg transition">
            Sulama Hesapla
          </button>
        </div>
        <div id="irrigationResult" class="mt-4 text-xs bg-slate-50 border border-slate-200 rounded-lg p-3 min-h-[100px] overflow-auto">
          Sonuç burada görünecek...
        </div>
      </div>
    </section>

    <footer class="text-center text-xs text-slate-500 pt-4">
      İnternet Programcılığı Dersi • FastMCP + Open-Meteo API + Render
    </footer>
  </main>

  <script>
    function copyUrl() {
      const url = document.getElementById("mcpUrl").innerText.trim();
      navigator.clipboard.writeText(url);
      alert("MCP bağlantı adresi kopyalandı: " + url);
    }

    async function testWeather() {
      const [lat, lon] = document.getElementById("cityWeather").value.split(",");
      const box = document.getElementById("weatherResult");
      box.innerText = "Yükleniyor...";
      const res = await fetch(`/api/weather?lat=${lat}&lon=${lon}&days=5`);
      const data = await res.json();
      box.innerHTML = data.tahmin.map(d =>
        `<div class="py-1 border-b border-slate-200 last:border-0">
          <strong>${d.tarih}</strong>: ${d.min_sicaklik_c}°C / ${d.max_sicaklik_c}°C • Yağış: %${d.yagis_olasiligi_yuzde} (${d.yagis_mm} mm)
        </div>`
      ).join("");
    }

    async function testSoil() {
      const [lat, lon] = document.getElementById("citySoil").value.split(",");
      const box = document.getElementById("soilResult");
      box.innerText = "Yükleniyor...";
      const res = await fetch(`/api/soil?lat=${lat}&lon=${lon}`);
      const d = await res.json();
      box.innerHTML = `
        <div><strong>Saat:</strong> ${d.saat}</div>
        <div><strong>Toprak Sıcaklığı:</strong> ${d.toprak_sicakligi_c} °C</div>
        <div><strong>Kök Bölgesi Nemi:</strong> %${d.kok_bolgesi_nemi_yuzde}</div>
        <div><strong>Durum:</strong> <span class="font-semibold text-emerald-700">${d.durum}</span></div>
      `;
    }

    async function testIrrigation() {
      const crop = document.getElementById("crop").value;
      const moisture = document.getElementById("moisture").value;
      const rain = document.getElementById("rain").value;
      const area = document.getElementById("area").value;
      const box = document.getElementById("irrigationResult");
      box.innerText = "Hesaplanıyor...";
      const res = await fetch(`/api/irrigation?crop=${crop}&moisture=${moisture}&rain=${rain}&area=${area}`);
      const d = await res.json();
      box.innerHTML = `
        <div><strong>Öneri:</strong> <span class="font-bold text-emerald-700">${d.oneri}</span></div>
        <div><strong>Önerilen Su:</strong> ${d.onerilen_su_mm} mm (${d.toplam_su_ton} ton)</div>
        ${d.tavsiye_zaman ? `<div><strong>Tavsiye Zaman:</strong> ${d.tavsiye_zaman}</div>` : ""}
        ${d.sebep ? `<div><strong>Sebep:</strong> ${d.sebep}</div>` : ""}
      `;
    }
  </script>
</body>
</html>
"""


@mcp.custom_route("/", methods=["GET"])
async def home(request: Request):
    return HTMLResponse(DASHBOARD_HTML)


@mcp.custom_route("/api/weather", methods=["GET"])
async def api_weather(request: Request):
    lat = float(request.query_params.get("lat", 37.91))
    lon = float(request.query_params.get("lon", 40.23))
    days = int(request.query_params.get("days", 5))
    data = await get_weather_forecast(lat, lon, days)
    return JSONResponse(data)


@mcp.custom_route("/api/soil", methods=["GET"])
async def api_soil(request: Request):
    lat = float(request.query_params.get("lat", 37.91))
    lon = float(request.query_params.get("lon", 40.23))
    data = await get_soil_moisture(lat, lon)
    return JSONResponse(data)


@mcp.custom_route("/api/irrigation", methods=["GET"])
async def api_irrigation(request: Request):
    crop = request.query_params.get("crop", "bugday")
    moisture = float(request.query_params.get("moisture", 22))
    rain = float(request.query_params.get("rain", 15))
    area = float(request.query_params.get("area", 10))
    data = await calculate_irrigation_needs(crop, moisture, rain, area)
    return JSONResponse(data)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)