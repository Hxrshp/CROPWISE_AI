import { useState } from "react";
import { Layout } from "@/components/layout/Layout";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { TrendingUp, Loader2, Thermometer, Wind, BarChart3, AlertCircle, CheckCircle2, CloudSun, MapPin } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { savePrediction } from "@/lib/history";

interface PredictionResult {
  predicted_yield: number;
  min_yield: number;
  max_yield: number;
  unit: string;
  risk_level: "low" | "medium" | "high";
  confidence: number;
  recommendations: {
    fertilizer: string;
    irrigation: string;
    general: string[];
  };
}

const cropTypes = [
  "Wheat", "Rice", "Corn/Maize", "Soybean", "Cotton",
  "Sugarcane", "Potato", "Tomato", "Onion", "Barley"
];

const soilTypes = [
  "Clay", "Sandy", "Loamy", "Silt", "Peat", "Chalky", "Saline"
];

const seasons = [
  { name: "Kharif (Monsoon)", value: "Kharif" },
  { name: "Rabi (Winter)", value: "Rabi" },
  { name: "Zaid (Summer)", value: "Zaid" }
];

export default function YieldPrediction() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [fetchingWeather, setFetchingWeather] = useState(false);
  const { toast } = useToast();

  const [formData, setFormData] = useState({
    cropType: "",
    location: "",
    soilType: "",
    temperature: "",
    humidity: "",
    season: "",
  });

  const handleInputChange = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const isFormValid = formData.cropType && formData.location && formData.season && formData.soilType;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isFormValid) {
      toast({
        title: "Incomplete Form",
        description: "Please fill in Crop, Location, Season, and Soil.",
        variant: "destructive",
      });
      return;
    }

    setLoading(true);
    try {
      const response = await fetch("http://localhost:8000/predict/yield", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          crop_type: formData.cropType,
          location: formData.location,
          soil_type: formData.soilType,
          temperature: parseFloat(formData.temperature) || 0,
          humidity: parseFloat(formData.humidity) || 0,
          season: formData.season,
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to fetch prediction");
      }

      const data = await response.json();

      setResult(data as PredictionResult);
      savePrediction({
        crop_type: formData.cropType,
        location: formData.location,
        predicted_yield: data.predicted_yield,
        min_yield: data.min_yield,
        max_yield: data.max_yield,
        unit: data.unit,
        risk_level: data.risk_level,
        confidence: data.confidence,
      });
      toast({
        title: "Prediction Ready",
        description: "Analysis based on your region's historical climate data.",
      });
    } catch (error) {
      console.error("Prediction error:", error);
      toast({
        title: "Prediction Failed",
        description: "Could not generate prediction. Please try again.",
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  const fetchWeatherByCoords = async (lat: number, lon: number) => {
    setFetchingWeather(true);
    try {
      const API_KEY = "ebd9cb275530e32cbbe9bd77a8f2e000";
      const response = await fetch(
        `https://api.openweathermap.org/data/2.5/weather?lat=${lat}&lon=${lon}&appid=${API_KEY}&units=metric`
      );

      if (!response.ok) throw new Error("Weather not found");

      const data = await response.json();
      setFormData(prev => ({
        ...prev,
        location: data.name,
        // We still fetch current temp/hum as a starting point, but the backend will NUDGE it towards the historical mean
        temperature: data.main.temp.toString(),
        humidity: data.main.humidity.toString(),
      }));

      toast({
        title: "Location Detected",
        description: `Using regional climate data for ${data.name}.`,
      });
    } catch (error) {
      console.error(error);
      toast({
        title: "Fetch Failed",
        description: "Could not fetch weather data for your location.",
        variant: "destructive",
      });
    } finally {
      setFetchingWeather(false);
    }
  };

  const useCurrentLocation = () => {
    if (!navigator.geolocation) {
      toast({
        title: "Not Supported",
        description: "Geolocation is not supported by your browser.",
        variant: "destructive",
      });
      return;
    }

    toast({
      title: "Detecting Location...",
      description: "Please allow location access.",
    });

    navigator.geolocation.getCurrentPosition(
      (position) => {
        fetchWeatherByCoords(position.coords.latitude, position.coords.longitude);
      },
      (error) => {
        toast({
          title: "Location Denied",
          description: "Please enter your city manually.",
          variant: "destructive",
        });
      }
    );
  };

  const fetchWeatherByName = async () => {
    if (!formData.location) {
      toast({
        title: "Location Required",
        description: "Please enter a location first.",
        variant: "destructive",
      });
      return;
    }

    const INDIAN_STATES = [
      "andhra", "telangana", "maharashtra", "punjab", "haryana", "gujarat", "karnataka", 
      "kerala", "tamil nadu", "tamilnadu", "bihar", "odisha", "west bengal", "bengal",
      "madhya pradesh", "uttar pradesh", "rajasthan", "himachal", "jammu", "kashmir",
      "chhattisgarh", "jharkhand", "assam", "goa", "sikkim", "manipur", "meghalaya"
    ];

    setFetchingWeather(true);
    try {
      const API_KEY = "ebd9cb275530e32cbbe9bd77a8f2e000";
      const response = await fetch(
        `https://api.openweathermap.org/data/2.5/weather?q=${formData.location}&appid=${API_KEY}&units=metric`
      );

      if (!response.ok) {
        // FALLBACK: If API fails, check if it's a known state we handle in backend
        const searchLoc = formData.location.toLowerCase();
        if (INDIAN_STATES.some(state => searchLoc.includes(state))) {
            const normalResponse = await fetch(`http://localhost:8000/api/climate/normals?location=${formData.location}&season=${formData.season || "Kharif"}`);
            if (normalResponse.ok) {
                const normalData = await normalResponse.json();
                setFormData(prev => ({
                    ...prev,
                    temperature: normalData.temperature.toString(),
                    humidity: normalData.humidity.toString(),
                }));

                toast({
                    title: "Regional Climate Loaded",
                    description: `Fetched seasonal averages for the ${normalData.region} region.`,
                });
                setFetchingWeather(false);
                return;
            }
        }
        throw new Error("Weather data not found");
      }

      const data = await response.json();
      setFormData(prev => ({
        ...prev,
        temperature: data.main.temp.toString(),
        humidity: data.main.humidity.toString(),
      }));

      toast({
        title: "Location Identified",
        description: `Identifying typical climate for ${data.name}.`,
      });
    } catch (error) {
      console.error(error);
      toast({
        title: "Location Details",
        description: "City details not found, but you can still predict yield using the state name.",
        variant: "default",
      });
    } finally {
      setFetchingWeather(false);
    }
  };

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case "low": return "text-success bg-success/10 border-success/20";
      case "medium": return "text-warning bg-warning/10 border-warning/20";
      case "high": return "text-destructive bg-destructive/10 border-destructive/20";
      default: return "text-muted-foreground bg-muted";
    }
  };

  return (
    <Layout>
      <div className="min-h-[calc(100vh-5rem)] py-12 bg-background">
        <div className="container mx-auto px-4">
          <div className="text-center mb-12 animate-fade-in">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary/10 text-primary mb-4">
              <TrendingUp className="w-4 h-4" />
              <span className="text-sm font-medium">Smart AI Yield Analytics</span>
            </div>
            <h1 className="font-display text-4xl font-bold text-foreground mb-4">
              Regional Yield Prediction
            </h1>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Our AI uses **Historical Climate Normals** for your specific region and season to ensure accurate long-term predictions.
            </p>
          </div>

          <div className="grid lg:grid-cols-2 gap-8 max-w-6xl mx-auto">
            <Card className="border-border/50 animate-fade-in shadow-lg">
              <CardHeader>
                <CardTitle className="font-display flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-primary" />
                  Field & Seasonal Parameters
                </CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleSubmit} className="space-y-6">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="cropType">Crop Type</Label>
                      <Select
                        value={formData.cropType}
                        onValueChange={(value) => handleInputChange("cropType", value)}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select crop" />
                        </SelectTrigger>
                        <SelectContent>
                          {cropTypes.map((crop) => (
                            <SelectItem key={crop} value={crop}>{crop}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="season">Current Season</Label>
                      <Select
                        value={formData.season}
                        onValueChange={(value) => handleInputChange("season", value)}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select season" />
                        </SelectTrigger>
                        <SelectContent>
                          {seasons.map((s) => (
                            <SelectItem key={s.value} value={s.value}>{s.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="location">Your Location (City/State)</Label>
                    <div className="flex gap-2">
                      <Input
                        id="location"
                        placeholder="e.g., Hyderabad, Telangana"
                        value={formData.location}
                        onChange={(e) => handleInputChange("location", e.target.value)}
                        className="flex-1"
                      />
                      <Button
                        type="button"
                        variant="outline"
                        size="icon"
                        onClick={useCurrentLocation}
                        disabled={fetchingWeather}
                        title="Detect my Region"
                      >
                        <MapPin className="h-4 w-4" />
                      </Button>
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        onClick={fetchWeatherByName}
                        disabled={fetchingWeather}
                      >
                        {fetchingWeather ? <Loader2 className="h-4 w-4 animate-spin" /> : "Identify Region"}
                      </Button>
                    </div>
                    <p className="text-[10px] text-muted-foreground ml-1">
                       The AI will look up historical averages for your region. 
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="soilType">Soil Type</Label>
                    <Select
                      value={formData.soilType}
                      onValueChange={(value) => handleInputChange("soilType", value)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select soil type" />
                      </SelectTrigger>
                      <SelectContent>
                        {soilTypes.map((soil) => (
                          <SelectItem key={soil} value={soil}>{soil}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="temperature" className="text-xs text-muted-foreground flex items-center gap-1">
                        <Thermometer className="w-3 h-3 text-destructive" />
                        Temp (°C) (Optional)
                      </Label>
                      <Input
                        id="temperature"
                        type="number"
                        placeholder="e.g., 28"
                        value={formData.temperature}
                        onChange={(e) => handleInputChange("temperature", e.target.value)}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="humidity" className="text-xs text-muted-foreground flex items-center gap-1">
                        <Wind className="w-3 h-3 text-primary" />
                        Humidity % (Optional)
                      </Label>
                      <Input
                        id="humidity"
                        type="number"
                        placeholder="e.g., 65"
                        value={formData.humidity}
                        onChange={(e) => handleInputChange("humidity", e.target.value)}
                      />
                    </div>
                  </div>

                  <Button
                    type="submit"
                    variant="hero"
                    size="lg"
                    className="w-full text-lg shadow-md"
                    disabled={loading || !isFormValid}
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin mr-2" />
                        Analyzing Historical Data...
                      </>
                    ) : (
                      <>
                        <TrendingUp className="w-5 h-5 mr-2" />
                        Predict Seasonal Yield
                      </>
                    )}
                  </Button>
                </form>
              </CardContent>
            </Card>

            <Card className={`border-border/50 animate-fade-in shadow-lg ${!result && "opacity-60"}`}>
              <CardHeader>
                <CardTitle className="font-display flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-primary" />
                  Yield Forecast
                </CardTitle>
              </CardHeader>
              <CardContent>
                {!result ? (
                  <div className="text-center py-20">
                    <div className="w-20 h-20 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                      <BarChart3 className="w-10 h-10 text-muted-foreground" />
                    </div>
                    <h3 className="font-display font-semibold text-xl text-foreground mb-2">
                      Waiting for Input
                    </h3>
                    <p className="text-muted-foreground px-8">
                      Select your crop and region to see how the seasonal climate will affect your harvest.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
                    <div className="text-center p-8 rounded-2xl bg-gradient-to-br from-primary/10 to-transparent border border-primary/20">
                      <div className="text-sm font-medium text-primary mb-2 uppercase tracking-wider">Estimated Harvest</div>
                      <div className="font-display text-5xl font-bold text-foreground mb-1">
                        {result.min_yield.toLocaleString()} - {result.max_yield.toLocaleString()}
                      </div>
                      <div className="text-xl text-muted-foreground">{result.unit}</div>
                    </div>

                    <div className={`p-5 rounded-2xl border flex items-center gap-4 ${getRiskColor(result.risk_level)}`}>
                      <AlertCircle className="w-8 h-8" />
                      <div>
                        <div className="text-xs font-bold uppercase tracking-widest opacity-70">Sustainability Risk</div>
                        <div className="text-lg font-bold">{result.risk_level.toUpperCase()}</div>
                      </div>
                    </div>

                    <div className="space-y-4">
                      <h4 className="font-semibold text-foreground flex items-center gap-2">
                         <div className="w-1 h-4 bg-primary rounded-full"></div>
                         Regional Recommendations
                      </h4>
                      <div className="grid gap-3">
                        <div className="p-4 rounded-xl bg-success/5 border border-success/10">
                          <h5 className="font-semibold text-success mb-1">Irrigation Strategy</h5>
                          <p className="text-foreground text-sm opacity-90">{result.recommendations.irrigation}</p>
                        </div>
                        <div className="p-4 rounded-xl bg-warning/5 border border-warning/10">
                          <h5 className="font-semibold text-warning mb-1">Fertilizer Care</h5>
                          <p className="text-foreground text-sm opacity-90">{result.recommendations.fertilizer}</p>
                        </div>
                      </div>
                      <div className="pt-4 border-t border-border/50">
                        <ul className="space-y-3">
                          {result.recommendations.general.map((tip, index) => (
                            <li key={index} className="flex items-start gap-3 text-sm text-muted-foreground bg-muted/30 p-2 rounded-lg">
                              <CheckCircle2 className="w-4 h-4 text-primary mt-0.5 flex-shrink-0" />
                              <span>{tip}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </Layout>
  );
}
