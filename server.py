import os
import httpx
from fastmcp import FastMCP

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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)