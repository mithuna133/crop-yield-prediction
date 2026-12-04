import 'package:flutter_test/flutter_test.dart';
import 'package:crop_yield_app/models/prediction_result.dart';
import 'package:crop_yield_app/utils/constants.dart';

void main() {
  test('Acres to hectares conversion constant matches standard factor', () {
    const acres = 2.5;
    final hectares = acres * AppConstants.acresToHectares;
    expect(hectares, closeTo(1.011715, 0.0001));
  });

  test('PredictionResult parses predict JSON accurately', () {
    final res = PredictionResult.fromPredictJson({
      'prediction_id': 7,
      'crop': 'Ragi',
      'state': 'Karnataka',
      'district': 'BENGALURU RURAL',
      'season': 'Kharif',
      'year': 2014,
      'rainfall_mm': 540.0,
      'area_input': 2.0,
      'area_unit': 'acres',
      'area_hectares': 0.8094,
      'predicted_yield': 2.1,
      'expected_production': 1.6997,
      'model_name': 'Random Forest Regressor',
      'advisories': ['Estimate only.'],
      'created_at': '2026-12-03 15:00:00',
    });

    expect(res.crop, 'Ragi');
    expect(res.location, 'BENGALURU RURAL, Karnataka');
    expect(res.predictedYield, 2.1);
    expect(res.expectedProduction, 1.6997);
  });
}
