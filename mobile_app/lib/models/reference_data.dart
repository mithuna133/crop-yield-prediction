class ReferenceData {
  final List<String> crops;
  final List<String> priorityCrops;
  final List<String> seasons;
  final Map<String, List<String>> seasonsByCrop;
  final Map<String, double> cropMedianYield;
  final Map<String, double> karnatakaCropMedianYield;
  final List<String> states;
  final Map<String, List<String>> districtsByState;
  final Map<String, Map<String, Map<String, double>>> rainfallLookup;
  final Map<String, Map<String, double>> stateRainfallLookup;
  final int minYear;
  final int maxYear;
  final int defaultYear;
  final String unsupportedFeaturesNote;

  ReferenceData({
    required this.crops,
    required this.priorityCrops,
    required this.seasons,
    required this.seasonsByCrop,
    required this.cropMedianYield,
    required this.karnatakaCropMedianYield,
    required this.states,
    required this.districtsByState,
    required this.rainfallLookup,
    required this.stateRainfallLookup,
    required this.minYear,
    required this.maxYear,
    required this.defaultYear,
    required this.unsupportedFeaturesNote,
  });

  double? getHistoricalRainfall(String state, String district, String season) {
    final distVal = rainfallLookup[state]?[district]?[season];
    if (distVal != null) return distVal;
    return stateRainfallLookup[state]?[season];
  }

  factory ReferenceData.fromApiResponses(
    Map<String, dynamic> cropsJson,
    Map<String, dynamic> locationsJson,
  ) {
    final rawSeasonsByCrop =
        (cropsJson['seasons_by_crop'] as Map<String, dynamic>? ?? {});
    final parsedSeasonsByCrop = <String, List<String>>{};
    rawSeasonsByCrop.forEach((k, v) {
      parsedSeasonsByCrop[k] = List<String>.from(v as List);
    });

    final parsedCropMedian = <String, double>{};
    (cropsJson['crop_median_yield'] as Map<String, dynamic>? ?? {})
        .forEach((k, v) {
      parsedCropMedian[k] = (v as num).toDouble();
    });

    final parsedKaMedian = <String, double>{};
    (cropsJson['karnataka_crop_median_yield'] as Map<String, dynamic>? ?? {})
        .forEach((k, v) {
      parsedKaMedian[k] = (v as num).toDouble();
    });

    final parsedDistricts = <String, List<String>>{};
    (locationsJson['districts_by_state'] as Map<String, dynamic>? ?? {})
        .forEach((k, v) {
      parsedDistricts[k] = List<String>.from(v as List);
    });

    final parsedRain = <String, Map<String, Map<String, double>>>{};
    (locationsJson['rainfall_lookup'] as Map<String, dynamic>? ?? {})
        .forEach((state, distMap) {
      final dOut = <String, Map<String, double>>{};
      (distMap as Map<String, dynamic>).forEach((dist, seasMap) {
        final sOut = <String, double>{};
        (seasMap as Map<String, dynamic>).forEach((seas, val) {
          sOut[seas] = (val as num).toDouble();
        });
        dOut[dist] = sOut;
      });
      parsedRain[state] = dOut;
    });

    final parsedStateRain = <String, Map<String, double>>{};
    (locationsJson['state_rainfall_lookup'] as Map<String, dynamic>? ?? {})
        .forEach((state, seasMap) {
      final sOut = <String, double>{};
      (seasMap as Map<String, dynamic>).forEach((seas, val) {
        sOut[seas] = (val as num).toDouble();
      });
      parsedStateRain[state] = sOut;
    });

    final yearRange =
        cropsJson['year_range'] as Map<String, dynamic>? ?? {};

    return ReferenceData(
      crops: List<String>.from(cropsJson['crops'] as List? ?? []),
      priorityCrops:
          List<String>.from(cropsJson['priority_crops'] as List? ?? []),
      seasons: List<String>.from(cropsJson['seasons'] as List? ?? []),
      seasonsByCrop: parsedSeasonsByCrop,
      cropMedianYield: parsedCropMedian,
      karnatakaCropMedianYield: parsedKaMedian,
      states: List<String>.from(locationsJson['states'] as List? ?? []),
      districtsByState: parsedDistricts,
      rainfallLookup: parsedRain,
      stateRainfallLookup: parsedStateRain,
      minYear: (yearRange['min'] as num?)?.toInt() ?? 1997,
      maxYear: (yearRange['max'] as num?)?.toInt() ?? 2014,
      defaultYear: (cropsJson['default_year'] as num?)?.toInt() ?? 2014,
      unsupportedFeaturesNote:
          (cropsJson['unsupported_features_note'] ?? '') as String,
    );
  }
}
