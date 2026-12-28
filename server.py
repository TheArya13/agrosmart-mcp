import os
import httpx
from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

# AgroSmart MCP Sunucusu
mcp = FastMCP("AgroSmart - Akıllı Tarım MCP Asistanı")

# Türkiye'nin 81 İli ve Koordinatları
ILLER = [
    ("Adana", 37.00, 35.32),
    ("Adıyaman", 37.76, 38.28),
    ("Afyonkarahisar", 38.76, 30.54),
    ("Ağrı", 39.72, 43.05),
    ("Aksaray", 38.37, 34.03),
    ("Amasya", 40.65, 35.83),
    ("Ankara", 39.93, 32.85),
    ("Antalya", 36.89, 30.71),
    ("Ardahan", 41.11, 42.70),
    ("Artvin", 41.18, 41.82),
    ("Aydın", 37.84, 27.85),
    ("Balıkesir", 39.65, 27.89),
    ("Bartın", 41.64, 32.34),
    ("Batman", 37.88, 41.13),
    ("Bayburt", 40.26, 40.23),
    ("Bilecik", 40.14, 29.98),
    ("Bingöl", 38.88, 40.50),
    ("Bitlis", 38.40, 42.11),
    ("Bolu", 40.73, 31.61),
    ("Burdur", 37.72, 30.29),
    ("Bursa", 40.18, 29.06),
    ("Çanakkale", 40.15, 26.41),
    ("Çankırı", 40.60, 33.62),
    ("Çorum", 40.55, 34.96),
    ("Denizli", 37.78, 29.09),
    ("Diyarbakır", 37.91, 40.23),
    ("Düzce", 40.84, 31.16),
    ("Edirne", 41.68, 26.56),
    ("Elazığ", 38.68, 39.22),
    ("Erzincan", 39.75, 39.49),
    ("Erzurum", 39.90, 41.27),
    ("Eskişehir", 39.78, 30.52),
    ("Gaziantep", 37.07, 37.38),
    ("Giresun", 40.91, 38.39),
    ("Gümüşhane", 40.46, 39.48),
    ("Hakkari", 37.57, 43.74),
    ("Hatay", 36.20, 36.16),
    ("Iğdır", 39.92, 44.04),
    ("Isparta", 37.76, 30.55),
    ("İstanbul", 41.01, 28.98),
    ("İzmir", 38.42, 27.14),
    ("Kahramanmaraş", 37.58, 36.93),
    ("Karabük", 41.20, 32.62),
    ("Karaman", 37.18, 33.22),
    ("Kars", 40.60, 43.10),
    ("Kastamonu", 41.38, 33.78),
    ("Kayseri", 38.73, 35.48),
    ("Kırıkkale", 39.85, 33.51),
    ("Kırklareli", 41.73, 27.22),
    ("Kırşehir", 39.15, 34.16),
    ("Kilis", 36.72, 37.12),
    ("Kocaeli", 40.77, 29.94),
    ("Konya", 37.87, 32.48),
    ("Kütahya", 39.42, 29.98),
    ("Malatya", 38.35, 38.31),
    ("Manisa", 38.61, 27.43),
    ("Mardin", 37.31, 40.74),
    ("Mersin", 36.80, 34.64),
    ("Muğla", 37.22, 28.36),
    ("Muş", 38.74, 41.49),
    ("Nevşehir", 38.62, 34.71),
    ("Niğde", 37.97, 34.68),
    ("Ordu", 40.98, 37.88),
    ("Osmaniye", 37.07, 36.25),
    ("Rize", 41.02, 40.52),
    ("Sakarya", 40.76, 30.40),
    ("Samsun", 41.29, 36.33),
    ("Siirt", 37.93, 41.94),
    ("Sinop", 42.03, 35.15),
    ("Sivas", 39.75, 37.02),
    ("Şanlıurfa", 37.16, 38.79),
    ("Şırnak", 37.52, 42.46),
    ("Tekirdağ", 40.98, 27.51),
    ("Tokat", 40.31, 36.55),
    ("Trabzon", 41.00, 39.72),
    ("Tunceli", 39.11, 39.55),
    ("Uşak", 38.68, 29.41),
    ("Van", 38.50, 43.38),
    ("Yalova", 40.65, 29.27),
    ("Yozgat", 39.82, 34.80),
    ("Zonguldak", 41.45, 31.79),
]

# Genişletilmiş Ürün Listesi: (kod, görünen_ad, hedef_nem_yuzde)
URUNLER = [
    ("bugday", "Buğday", 30),
    ("arpa", "Arpa", 28),
    ("yulaf", "Yulaf", 32),
    ("cavdar", "Çavdar", 28),
    ("misir", "Mısır", 38),
    ("celtik", "Çeltik (Pirinç)", 60),
    ("pamuk", "Pamuk", 35),
    ("aycicegi", "Ayçiçeği", 32),
    ("seker_pancari", "Şeker Pancarı", 40),
    ("soya", "Soya", 36),
    ("patates", "Patates", 42),
    ("sogan", "Soğan", 38),
    ("sarimsak", "Sarımsak", 34),
    ("domates", "Domates", 45),
    ("biber", "Biber", 42),
    ("patlican", "Patlıcan", 44),
    ("salatalik", "Salatalık", 48),
    ("kabak", "Kabak", 42),
    ("karpuz", "Karpuz", 35),
    ("kavun", "Kavun", 34),
    ("mercimek", "Mercimek", 26),
    ("nohut", "Nohut", 25),
    ("fasulye", "Fasulye", 40),
    ("uzum", "Üzüm", 28),
    ("elma", "Elma", 36),
    ("kayisi", "Kayısı", 34),
    ("kiraz", "Kiraz", 36),
    ("cilek", "Çilek", 50),
    ("findik", "Fındık", 40),
    ("zeytin", "Zeytin", 25),
    ("cay", "Çay", 55),
    ("antep_fistigi", "Antep Fıstığı", 22),
]

CITY_OPTIONS_HTML = "\n".join(
    f'<option value="{lat},{lon}"{" selected" if name == "Diyarbakır" else ""}>{name} ({lat:.2f}, {lon:.2f})</option>'
    for name, lat, lon in ILLER
)

CROP_OPTIONS_HTML = "\n".join(
    f'<option value="{kod}">{ad}</option>'
    for kod, ad, _ in URUNLER
)

HEDEF_NEM_TABLOSU = {kod: nem for kod, _, nem in URUNLER}


@mcp.tool()
async def get_weather_forecast(latitude: float, longitude: float, days: int = 5) -> dict:
    """
    Verilen enlem ve boylam için Open-Meteo API üzerinden gerçek hava durumu tahmini getirir.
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
    urun = crop_type.lower().strip()
    hedef = HEDEF_NEM_TABLOSU.get(urun, 35)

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


# --- WEB ARAYÜZÜ (81 İl, 32 Ürün ve Açıklayıcı Etiketler) ---

DASHBOARD_HTML = f"""<!DOCTYPE html>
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
          Open-Meteo Gerçek Zamanlı Veri Entegreli Claude MCP Sunucusu • 81 İl & 32 Ürün Destekli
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
          <div>
            <label for="cityWeather" class="block text-xs font-medium text-slate-600 mb-1">Şehir Seçimi (81 İl)</label>
            <select id="cityWeather" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
              {CITY_OPTIONS_HTML}
            </select>
          </div>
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
          <div>
            <label for="citySoil" class="block text-xs font-medium text-slate-600 mb-1">Şehir Seçimi (81 İl)</label>
            <select id="citySoil" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">
              {CITY_OPTIONS_HTML}
            </select>
          </div>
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
          <div>
            <label for="crop" class="block text-xs font-medium text-slate-600 mb-1">Ürün Seçimi (32 Ürün)</label>
            <select id="crop" class="w-full border border-slate-300 rounded-lg px-3 py-1.5">
              {CROP_OPTIONS_HTML}
            </select>
          </div>
          <div class="grid grid-cols-2 gap-2">
            <div>
              <label for="moisture" class="block text-xs font-medium text-slate-600 mb-1">Toprak Nemi (%)</label>
              <input id="moisture" type="number" value="22" placeholder="Örn: 22" class="w-full border border-slate-300 rounded-lg px-3 py-1.5" />
            </div>
            <div>
              <label for="rain" class="block text-xs font-medium text-slate-600 mb-1">Yağış Olasılığı (%)</label>
              <input id="rain" type="number" value="15" placeholder="Örn: 15" class="w-full border border-slate-300 rounded-lg px-3 py-1.5" />
            </div>
          </div>
          <div>
            <label for="area" class="block text-xs font-medium text-slate-600 mb-1">Tarla Alanı (Dekar / Dönüm)</label>
            <input id="area" type="number" value="10" placeholder="Örn: 10" class="w-full border border-slate-300 rounded-lg px-3 py-1.5" />
          </div>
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
      İnternet Programcılığı Dersi • FastMCP + Open-Meteo API + Render • Türkiye 81 İl & 32 Ürün Destekli
    </footer>
  </main>

  <script>
    function copyUrl() {{
      const url = document.getElementById("mcpUrl").innerText.trim();
      navigator.clipboard.writeText(url);
      alert("MCP bağlantı adresi kopyalandı: " + url);
    }}

    async function testWeather() {{
      const [lat, lon] = document.getElementById("cityWeather").value.split(",");
      const box = document.getElementById("weatherResult");
      box.innerText = "Yükleniyor...";
      const res = await fetch(`/api/weather?lat=${{lat}}&lon=${{lon}}&days=5`);
      const data = await res.json();
      box.innerHTML = data.tahmin.map(d =>
        `<div class="py-1 border-b border-slate-200 last:border-0">
          <strong>${{d.tarih}}</strong>: ${{d.min_sicaklik_c}}°C / ${{d.max_sicaklik_c}}°C • Yağış: %${{d.yagis_olasiligi_yuzde}} (${{d.yagis_mm}} mm)
        </div>`
      ).join("");
    }}

    async function testSoil() {{
      const [lat, lon] = document.getElementById("citySoil").value.split(",");
      const box = document.getElementById("soilResult");
      box.innerText = "Yükleniyor...";
      const res = await fetch(`/api/soil?lat=${{lat}}&lon=${{lon}}`);
      const d = await res.json();
      box.innerHTML = `
        <div><strong>Saat:</strong> ${{d.saat}}</div>
        <div><strong>Toprak Sıcaklığı:</strong> ${{d.toprak_sicakligi_c}} °C</div>
        <div><strong>Kök Bölgesi Nemi:</strong> %${{d.kok_bolgesi_nemi_yuzde}}</div>
        <div><strong>Durum:</strong> <span class="font-semibold text-emerald-700">${{d.durum}}</span></div>
      `;
    }}

    async function testIrrigation() {{
      const crop = document.getElementById("crop").value;
      const moisture = document.getElementById("moisture").value;
      const rain = document.getElementById("rain").value;
      const area = document.getElementById("area").value;
      const box = document.getElementById("irrigationResult");
      box.innerText = "Hesaplanıyor...";
      const res = await fetch(`/api/irrigation?crop=${{crop}}&moisture=${{moisture}}&rain=${{rain}}&area=${{area}}`);
      const d = await res.json();
      box.innerHTML = `
        <div><strong>Öneri:</strong> <span class="font-bold text-emerald-700">${{d.oneri}}</span></div>
        <div><strong>Önerilen Su:</strong> ${{d.onerilen_su_mm}} mm (${{d.toplam_su_ton}} ton)</div>
        ${{d.tavsiye_zaman ? `<div><strong>Tavsiye Zaman:</strong> ${{d.tavsiye_zaman}}</div>` : ""}}
        ${{d.sebep ? `<div><strong>Sebep:</strong> ${{d.sebep}}</div>` : ""}}
      `;
    }}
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