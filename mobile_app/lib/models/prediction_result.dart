class PredictionResult {
  final int predictionId;
  final String crop;
  final String state;
  final String district;
  final String location;
  final String season;
  final int year;
  final double rainfallMm;
  final double? historicalAvgRainfallMm;
  final double areaInput;
  final String areaUnit;
  final double areaHectares;
  final double predictedYield;
  final double expectedProduction;
  final double? nationalMedianYield;
  final double? karnatakaMedianYield;
  final String modelName;
  final List<String> advisories;
  final String createdAt;

  PredictionResult({
    required this.predictionId,
    required this.crop,
    required this.state,
    required this.district,
    required this.location,
    required this.season,
    required this.year,
    required this.rainfallMm,
    this.historicalAvgRainfallMm,
    required this.areaInput,
    required this.areaUnit,
    required this.areaHectares,
    required this.predictedYield,
    required this.expectedProduction,
    this.nationalMedianYield,
    this.karnatakaMedianYield,
    required this.modelName,
    required this.advisories,
    required this.createdAt,
  });

  factory PredictionResult.fromPredictJson(Map<String, dynamic> json) {
    final dist = (json['district'] ?? '') as String;
    final st = (json['state'] ?? '') as String;
    return PredictionResult(
      predictionId: (json['prediction_id'] as num?)?.toInt() ?? 0,
      crop: (json['crop'] ?? '') as String,
      state: st,
      district: dist,
      location: dist.isNotEmpty && st.isNotEmpty ? '$dist, $st' : st,
      season: (json['season'] ?? '') as String,
      year: (json['year'] as num?)?.toInt() ?? 2014,
      rainfallMm: (json['rainfall_mm'] as num?)?.toDouble() ?? 0.0,
      historicalAvgRainfallMm:
          (json['historical_avg_rainfall_mm'] as num?)?.toDouble(),
      areaInput: (json['area_input'] as num?)?.toDouble() ??
          (json['area_hectares'] as num?)?.toDouble() ??
          0.0,
      areaUnit: (json['area_unit'] ?? 'hectares') as String,
      areaHectares: (json['area_hectares'] as num?)?.toDouble() ?? 0.0,
      predictedYield: (json['predicted_yield'] as num?)?.toDouble() ?? 0.0,
      expectedProduction:
          (json['expected_production'] as num?)?.toDouble() ?? 0.0,
      nationalMedianYield:
          (json['national_median_yield'] as num?)?.toDouble(),
      karnatakaMedianYield:
          (json['karnataka_median_yield'] as num?)?.toDouble(),
      modelName: (json['model_name'] ?? 'Random Forest Regressor') as String,
      advisories: List<String>.from(json['advisories'] as List? ?? []),
      createdAt: (json['created_at'] ?? '') as String,
    );
  }

  factory PredictionResult.fromHistoryJson(Map<String, dynamic> json) {
    final input = json['input_data'] as Map<String, dynamic>? ?? {};
    final locationStr = (json['location'] ?? '') as String;
    final parts = locationStr.split(',').map((e) => e.trim()).toList();
    final dist = (input['district'] ?? (parts.isNotEmpty ? parts.first : ''))
        as String;
    final st =
        (input['state'] ?? (parts.length > 1 ? parts.last : '')) as String;

    return PredictionResult(
      predictionId: (json['id'] as num?)?.toInt() ?? 0,
      crop: (json['crop'] ?? '') as String,
      state: st,
      district: dist,
      location: locationStr,
      season: (json['season'] ?? '') as String,
      year: (input['year'] as num?)?.toInt() ?? 2014,
      rainfallMm: (input['rainfall_mm'] as num?)?.toDouble() ?? 0.0,
      historicalAvgRainfallMm:
          (input['historical_avg_rainfall_mm'] as num?)?.toDouble(),
      areaInput: (input['area_input'] as num?)?.toDouble() ??
          (json['area_hectares'] as num?)?.toDouble() ??
          0.0,
      areaUnit: (input['area_unit'] ?? 'hectares') as String,
      areaHectares: (json['area_hectares'] as num?)?.toDouble() ?? 0.0,
      predictedYield: (json['predicted_yield'] as num?)?.toDouble() ?? 0.0,
      expectedProduction:
          (json['expected_production'] as num?)?.toDouble() ?? 0.0,
      nationalMedianYield:
          (input['national_median_yield'] as num?)?.toDouble(),
      karnatakaMedianYield:
          (input['karnataka_median_yield'] as num?)?.toDouble(),
      modelName: (input['model_name'] ?? 'Random Forest Regressor') as String,
      advisories: List<String>.from(input['advisories'] as List? ?? []),
      createdAt: (json['created_at'] ?? '') as String,
    );
  }
}
