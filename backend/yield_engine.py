from pydantic import BaseModel
from typing import List, Dict, Optional
import random

class YieldInput(BaseModel):
    crop_type: str
    location: str
    soil_type: str
    temperature: float
    humidity: float
    season: str # "Kharif", "Rabi", "Zaid"

class YieldResult(BaseModel):
    predicted_yield: float
    min_yield: float
    max_yield: float
    unit: str
    risk_level: str  # "low", "medium", "high"
    confidence: float
    recommendations: Dict[str, str | List[str]]


# Indian Agro-Climatic Zones (Historical Averages)
# Categories: Hills (Himalayas), Plains (North/East), Plateau (Central), Coastal (South/West), Desert (West)
CLIMATE_DB = {
    "Hills": { # JK, LA, HP, UK, NE-Hills
        "Kharif": (21, 75),
        "Rabi": (6, 55), # Cold winters
        "Zaid": (18, 40)
    },
    "Plains": { # PB, HR, UP, DL, BI, WB
        "Kharif": (31, 75),
        "Rabi": (17, 45),
        "Zaid": (36, 30)
    },
    "Plateau": { # MH, TG, MP, CG, KA-Interiors
        "Kharif": (28, 80),
        "Rabi": (22, 50),
        "Zaid": (39, 20) # High summer heat
    },
    "Coastal": { # TN, KL, AP, GA, OD, KA-Coast, MH-Coast
        "Kharif": (28, 85),
        "Rabi": (25, 70),
        "Zaid": (32, 75) # High humidity
    },
    "Desert": { # RJ, North-GJ
        "Kharif": (34, 50),
        "Rabi": (18, 25),
        "Zaid": (42, 10) # Extreme dry heat
    },
    "Default": {
        "Kharif": (28, 70),
        "Rabi": (18, 45),
        "Zaid": (32, 40)
    }
}

class YieldEngine:
    def __init__(self):
        self.crop_data = {
            "Wheat": {
                "ideal_temp": (15, 25),
                "ideal_seasons": ["Rabi"],
                "ideal_soil": ["Loamy", "Clay"],
                "base_yield": 4000, 
                "unit": "kg/ha"
            },
            "Rice": {
                "ideal_temp": (20, 35),
                "ideal_seasons": ["Kharif"],
                "ideal_soil": ["Clay", "Loamy", "Silt"],
                "base_yield": 5000,
                "unit": "kg/ha"
            },
            "Corn/Maize": {
                "ideal_temp": (18, 27),
                "ideal_seasons": ["Kharif", "Rabi"],
                "ideal_soil": ["Loamy", "Silt"],
                "base_yield": 6000,
                "unit": "kg/ha"
            },
            "Soybean": {
                "ideal_temp": (20, 30),
                "ideal_seasons": ["Kharif"],
                "ideal_soil": ["Loamy", "Sandy"],
                "base_yield": 3000,
                "unit": "kg/ha"
            },
            "Cotton": {
                "ideal_temp": (25, 35),
                "ideal_seasons": ["Kharif"],
                "ideal_soil": ["Loamy", "Clay"],
                "base_yield": 2000,
                "unit": "kg/ha"
            },
            "Sugarcane": {
                "ideal_temp": (20, 35),
                "ideal_seasons": ["Kharif", "Rabi"],
                "ideal_soil": ["Loamy", "Clay"],
                "base_yield": 80000,
                "unit": "kg/ha"
            },
            "Potato": {
                "ideal_temp": (15, 20),
                "ideal_seasons": ["Rabi"],
                "ideal_soil": ["Sandy", "Loamy"],
                "base_yield": 25000,
                "unit": "kg/ha"
            },
            "Tomato": {
                "ideal_temp": (20, 25),
                "ideal_seasons": ["Kharif", "Rabi", "Zaid"],
                "ideal_soil": ["Loamy", "Sandy"],
                "base_yield": 40000,
                "unit": "kg/ha"
            },
            "Onion": {
                "ideal_temp": (15, 25),
                "ideal_seasons": ["Rabi", "Kharif"],
                "ideal_soil": ["Loamy", "Sandy"],
                "base_yield": 20000,
                "unit": "kg/ha"
            },
            "Barley": {
                "ideal_temp": (12, 20),
                "ideal_seasons": ["Rabi"],
                "ideal_soil": ["Loamy", "Clay"],
                "base_yield": 3500,
                "unit": "kg/ha"
            }
        }

    def _get_region(self, location: str) -> str:
        loc = location.lower()
        # HILLS: JK, LA, HP, UK, NE-States
        if any(x in loc for x in ["jamm", "kashmir", "laddakh", "ladakh", "himachal", "uttarakh", "sikkim", "arunachal", "megha", "nagalan", "manipu", "mizora"]):
            return "Hills"
        # DESERT: Rajasthan, Kutch
        if any(x in loc for x in ["rajasthan", "kutch", "bikaner", "jaisalmer", "jodhpur"]):
            return "Desert"
        # COASTAL: KL, TN, AP, OR, GA, MH/KA Coasts
        if any(x in loc for x in ["kerala", "tamil", "chennai", "andhra", "vizag", "odisha", "goa", "konkan", "mangalore"]):
            return "Coastal"
        # PLATEAU: TG, MH, MP, CG, KA-Interiors
        if any(x in loc for x in ["telangana", "hyderabad", "maharashtra", "pune", "mumbai", "madhya pradesh", "chhattis", "karnataka", "bangalore"]):
            return "Plateau"
        # PLAINS: PB, HR, UP, DL, BI, WB
        if any(x in loc for x in ["punjab", "haryana", "delhi", "uttar pradesh", "bihar", "bengal", "kolkata"]):
            return "Plains"
        return "Default"

    def predict(self, data: YieldInput) -> YieldResult:
        crop_info = self.crop_data.get(data.crop_type)
        if not crop_info:
            return YieldResult(
                predicted_yield=0, min_yield=0, max_yield=0,
                unit="kg/ha", risk_level="high", confidence=0.0,
                recommendations={
                    "fertilizer": "N/A", "irrigation": "N/A", "general": ["No data."]
                }
            )

        # CLIMATE NORMAL + ANOMALY DETECTION
        region = self._get_region(data.location)
        seasonal_avg_temp, seasonal_avg_hum = CLIMATE_DB[region][data.season]
        
        # Check for Extreme Anomalies (e.g., -14°C in summer)
        # If the gap between input and average is > 15°C, it's a severe weather event
        is_extreme_event = False
        temp_to_use = seasonal_avg_temp
        hum_to_use = seasonal_avg_hum

        if data.temperature != 0: 
            temp_diff = abs(data.temperature - seasonal_avg_temp)
            if temp_diff > 15:
                is_extreme_event = True
                temp_to_use = data.temperature
            elif -10 <= data.temperature <= 55:
                temp_to_use = (seasonal_avg_temp * 0.6) + (data.temperature * 0.4)
            else:
                temp_to_use = seasonal_avg_temp

        if data.humidity > 0:
            hum_to_use = (seasonal_avg_hum * 0.7) + (data.humidity * 0.3)

        score = 100.0
        details = []
        risk_factors = []

        if is_extreme_event:
            score -= 85 # Catastrophic penalty
            details.append(f"\u26a0\ufe0f EXTREME WEATHER ANOMALY: {data.temperature}\u00b0C is atypical for this region/season. High risk of total crop failure.")
            risk_factors.append("Extreme weather anomaly")

        if data.season not in crop_info["ideal_seasons"]:
            score -= 50
            details.append(f"Seasonal Mismatch: {data.crop_type} is usually grown in {', '.join(crop_info['ideal_seasons'])}.")
            risk_factors.append("Timing risk")

        min_temp, max_temp = crop_info["ideal_temp"]
        if temp_to_use < min_temp:
            penalty = (min_temp - temp_to_use) * 4
            score -= penalty
            details.append(f"Region is cooler ({round(temp_to_use, 1)}\u00b0C) than ideal.")
            risk_factors.append("Cold stress")
        elif temp_to_use > max_temp:
            penalty = (temp_to_use - max_temp) * 4
            score -= penalty
            details.append(f"Region is warmer ({round(temp_to_use, 1)}\u00b0C) than ideal.")
            risk_factors.append("Heat stress")

        if data.season == "Kharif" and hum_to_use < 60:
            score -= 20
            details.append("Kharif crops need high moisture; indicators suggest dry spells.")
            risk_factors.append("Water stress")

        if data.soil_type not in crop_info["ideal_soil"]:
            score -= 30
            details.append(f"Soil '{data.soil_type}' is suboptimal. Ideal: {', '.join(crop_info['ideal_soil'])}.")
            risk_factors.append("Soil mismatch")

        score = max(5, min(100, score))
        estimated_yield = crop_info["base_yield"] * (score / 100)
        confidence = 0.85 if data.location != "Unknown" else 0.50

        return YieldResult(
            predicted_yield=round(estimated_yield, 2),
            min_yield=round(estimated_yield * 0.9, 2),
            max_yield=round(estimated_yield * 1.1, 2),
            unit=crop_info["unit"],
            risk_level="low" if score > 75 else "medium" if score > 40 else "high",
            confidence=confidence,
            recommendations=self._generate_recommendations(data, crop_info, risk_factors, details)
        )

    def _generate_recommendations(self, data: YieldInput, crop_info: dict, risk_factors: List[str], details: List[str]) -> Dict:
        recs = {
            "fertilizer": "Apply balanced NPK fertilizer based on current soil conditions.",
            "irrigation": "Ensure consistent moisture support for the crop.",
            "general": ["Implement integrated pest management (IPM) practices."]
        }

        if "Water stress" in risk_factors:
            recs["irrigation"] = "Drought risk detected! Implement drip irrigation immediately."
        elif "Heat stress" in risk_factors:
            recs["irrigation"] = "High heat risk. Increase irrigation frequency to early morning/late evening."
        elif "Cold stress" in risk_factors:
            recs["irrigation"] = "Maintain light, frequent irrigation to keep soil temperature stable."
        elif any("Seasonal" in r for r in risk_factors):
             recs["irrigation"] = "Wait for the correct season or use a greenhouse for water management."

        if "Soil mismatch" in risk_factors:
            if data.soil_type == "Sandy":
                recs["fertilizer"] = "Sandy soil leaches nutrients quickly. Use slow-release fertilizers."
            elif data.soil_type == "Clay":
                recs["fertilizer"] = "Clay soil is prone to compaction. Use gypsum or compost."
            else:
                recs["fertilizer"] = "Soil is suboptimal. Add organic mulch to improve health."
        
        if "Cold stress" in risk_factors:
            recs["general"].append("Use plastic mulching or row covers to trap ground heat.")
            recs["general"].append("Consider frost protection measures if temperatures drop.")

        if "Timing risk" in risk_factors:
            recs["general"].append(f"Select shorter-duration varieties suited for {data.season}.")

        if details:
            recs["general"] = details[:2] + recs["general"]
        
        if data.crop_type == "Rice":
            recs["irrigation"] = "Ensure 2-5cm of standing water." if "Water stress" not in risk_factors else recs["irrigation"]
        
        return recs

    def get_normals(self, location: str, season: str) -> Dict[str, float]:
        region = self._get_region(location)
        # Handle 'Season' being empty/invalid
        s = season if season in ["Kharif", "Rabi", "Zaid"] else "Kharif"
        temp, hum = CLIMATE_DB[region][s]
        return {"temperature": float(temp), "humidity": float(hum), "region": region}

yield_engine = YieldEngine()

